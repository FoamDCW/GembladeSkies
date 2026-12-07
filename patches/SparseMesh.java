package com.gemblade.skies;

import android.graphics.*;
import android.os.SystemClock;
import android.util.Log;
import java.util.Arrays;

/** Experimental alpha-aware indexed mesh, with conservative device-local pixel gate.
 * The original bitmap mesh is the safe default and remains available on every device.
 */
final class SparseMesh {
    interface Evaluator {void evaluate(float t,float[] dest);}
    private final Bitmap image;
    private final int nx,ny,kind,full,candidate;
    private final float[] tex;
    private final Paint indexedPaint;
    private short[] selected;
    private final RendererMemo memo;
    private static final long TRIAL_NS=900_000_000L;
    private static final float[] POSES={0f,.31f,1.27f};
    private static final float[] SCALES={1f,1.25f,1.5f};
    SparseMesh(int kind,Bitmap image,int nx,int ny,float[] grid,Evaluator evaluator,RendererMemo memo){
        this.memo=memo;this.kind=kind;this.image=image;this.nx=nx;this.ny=ny;full=2*nx*ny;
        int w=image.getWidth(),h=image.getHeight();
        tex=new float[grid.length];
        setTextureCoordinates(false);
        indexedPaint=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
        indexedPaint.setShader(new BitmapShader(image,Shader.TileMode.CLAMP,Shader.TileMode.CLAMP));
        int[] pixels=new int[w*h];image.getPixels(pixels,0,w,0,0,w,h);
        short[] a=new short[full*3],b=new short[a.length];
        int n=0;
        for(int y=0;y<ny;y++)for(int x=0;x<nx;x++){
            // Keep a two-texel filter margin. Never remove a cell with nonzero alpha nearby.
            int l=Math.max(0,x*w/nx-2),r=Math.min(w,((x+1)*w+nx-1)/nx+2);
            int t=Math.max(0,y*h/ny-2),bottom=Math.min(h,((y+1)*h+ny-1)/ny+2);
            boolean visible=false;
            for(int yy=t;yy<bottom&&!visible;yy++)for(int xx=l;xx<r;xx++)if((pixels[yy*w+xx]>>>24)!=0){visible=true;break;}
            if(!visible)continue;
            short i=(short)(y*(nx+1)+x),j=(short)(i+1),m=(short)(i+nx+1),q=(short)(m+1);
            a[n]=i;a[n+1]=j;a[n+2]=m;a[n+3]=j;a[n+4]=q;a[n+5]=m;
            b[n]=i;b[n+1]=j;b[n+2]=q;b[n+3]=i;b[n+4]=q;b[n+5]=m;n+=6;
        }
        candidate=n/3;
        String reason="insufficient_saving";
        if(candidate>0&&candidate*100<=full*85){
            long start=SystemClock.elapsedRealtimeNanos(),deadline=start+TRIAL_NS;
            int cached=memo.get(kind,full,candidate),choice=0;
            boolean hit=false;
            try{
                short[][] options={Arrays.copyOf(a,n),Arrays.copyOf(b,n)};
                if(cached==0){hit=true;reason="cached_original";}
                else if(cached>0){
                    int variant=cached-1;
                    setTextureCoordinates(variant/2==1);
                    // Recheck sampled image equality on each launch. Only the timing trial is skipped.
                    if(matches(options[variant%2],grid,evaluator,deadline)){
                        selected=options[variant%2];choice=cached;hit=true;reason="pixel_match";
                    }else memo.invalidate(kind);
                }
                if(!hit){
                    reason="pixel_mismatch_or_budget";
                    search:
                    for(int mode=0;mode<2;mode++){
                        setTextureCoordinates(mode==1);
                        for(int diagonal=0;diagonal<2;diagonal++){
                            if(expired(deadline))break search;
                            short[] indices=options[diagonal];
                            if(!matches(indices,grid,evaluator,deadline))continue;
                            reason="benchmark_rejected";
                            if(faster(indices,grid,evaluator,deadline)){
                                selected=indices;choice=1+mode*2+diagonal;reason="pixel_match";break search;
                            }
                            break search;
                        }
                    }
                    memo.put(kind,full,candidate,choice);
                }
            }catch(RuntimeException|OutOfMemoryError e){selected=null;choice=0;hit=false;reason="validation_fallback";memo.invalidate(kind);}
            Log.i("GembladeRendererMemo","patch="+kind+" mode="+(hit?"hit":"trial")+" choice="+choice+" elapsed_ms="+((SystemClock.elapsedRealtimeNanos()-start)/1_000_000L));
            if(!hit)Log.i("GembladeSparseBench","patch="+kind+" trial_ms="+((SystemClock.elapsedRealtimeNanos()-start)/1_000_000L)+" selected="+(selected!=null));
        }
        Log.i("GembladeSparse","patch="+kind+" full="+full+" candidate="+candidate+" selected="+triangles()+" reason="+reason);
    }
    private static boolean expired(long deadline){return Thread.currentThread().isInterrupted()||SystemClock.elapsedRealtimeNanos()>=deadline;}
    private void setTextureCoordinates(boolean stepFirst){
        int w=image.getWidth(),h=image.getHeight();
        float dx=w/(float)nx,dy=h/(float)ny;
        for(int y=0;y<=ny;y++)for(int x=0;x<=nx;x++){
            int k=2*(y*(nx+1)+x);
            tex[k]=stepFirst?x*dx:w*x/(float)nx;
            tex[k+1]=stepFirst?y*dy:h*y/(float)ny;
        }
    }
    int triangles(){return selected==null?full:selected.length/3;}
    /** Paired offscreen software raster comparison, same texture/poses/scale/canvas.
     * Alternate measurement order to reduce warm-up bias. A slow or inconclusive
     * candidate remains disabled. Timing is local CPU raster cost, not display FPS.
     */
    private boolean faster(short[] indices,float[] grid,Evaluator evaluator,long deadline){
        Bitmap target=null;
        try{
            int w=(int)Math.ceil((image.getWidth()+32)*1.5),h=(int)Math.ceil((image.getHeight()+32)*1.5);
            if(expired(deadline))return false;
            target=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
            target.setDensity(Bitmap.DENSITY_NONE);
            Canvas canvas=new Canvas(target);
            Paint reference=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
            float[][] poses=new float[POSES.length][grid.length];
            for(int i=0;i<POSES.length;i++)evaluator.evaluate(POSES[i],poses[i]);
            boolean accepted=true;
            for(float scale:new float[]{1.25f,1.5f}){
                canvas.save();
                canvas.scale(scale,scale);canvas.translate(16-grid[0],16-grid[1]);
                for(int i=0;i<2;i++){
                    target.eraseColor(0xff17324e);canvas.drawBitmapMesh(image,nx,ny,poses[i],0,null,0,reference);
                    target.eraseColor(0xff17324e);indexed(canvas,poses[i],indices);
                }
                for(int round=0;round<2;round++){
                    long baseline,trial;
                    if(round==0){
                        baseline=batch(canvas,target,poses,indices,reference,false,deadline);
                        trial=batch(canvas,target,poses,indices,reference,true,deadline);
                    }else{
                        trial=batch(canvas,target,poses,indices,reference,true,deadline);
                        baseline=batch(canvas,target,poses,indices,reference,false,deadline);
                    }
                    if(baseline<=0||trial<=0){canvas.restore();return false;}
                    boolean pass=trial<=baseline*.90;
                    Log.i("GembladeSparseBench","patch="+kind+" scale="+scale+" round="+round+" baseline_ns="+baseline+" trial_ns="+trial+" pass="+pass);
                    accepted&=pass;
                }
                canvas.restore();
            }
            return accepted;
        }finally{if(target!=null)target.recycle();}
    }
    private long batch(Canvas canvas,Bitmap target,float[][] poses,short[] indices,Paint reference,boolean sparse,long deadline){
        long sum=0;
        for(int i=0;i<6;i++){
            if(expired(deadline))return -1;
            target.eraseColor(0xff17324e);
            long begin=SystemClock.elapsedRealtimeNanos();
            if(sparse)indexed(canvas,poses[i%poses.length],indices);
            else canvas.drawBitmapMesh(image,nx,ny,poses[i%poses.length],0,null,0,reference);
            sum+=SystemClock.elapsedRealtimeNanos()-begin;
        }
        return sum;
    }
    private void indexed(Canvas c,float[] vertices,short[] indices){
        c.drawVertices(Canvas.VertexMode.TRIANGLES,vertices.length,vertices,0,tex,0,null,0,indices,0,indices.length,indexedPaint);
    }
    private boolean matches(short[] indices,float[] grid,Evaluator evaluator,long deadline){
        if(expired(deadline))return false;
        int w=(int)Math.ceil((image.getWidth()+32)*1.5),h=(int)Math.ceil((image.getHeight()+32)*1.5);
        Bitmap original=null,trial=null;
        try{
            original=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
            trial=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
            original.setDensity(Bitmap.DENSITY_NONE);trial.setDensity(Bitmap.DENSITY_NONE);
            Canvas c1=new Canvas(original),c2=new Canvas(trial);
            Paint reference=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
            float[] verts=new float[grid.length];
            int[] p1=new int[w*h],p2=new int[w*h];
            for(float scale:SCALES){
                for(float t:POSES){
                    for(int background:new int[]{0,0xff17324e}){
                        if(expired(deadline))return false;
                        evaluator.evaluate(t,verts);
                        original.eraseColor(background);trial.eraseColor(background);
                        c1.save();c2.save();
                        c1.scale(scale,scale);c2.scale(scale,scale);
                        c1.translate(16-grid[0],16-grid[1]);c2.translate(16-grid[0],16-grid[1]);
                        c1.drawBitmapMesh(image,nx,ny,verts,0,null,0,reference);
                        indexed(c2,verts,indices);
                        c1.restore();c2.restore();
                        original.getPixels(p1,0,w,0,0,w,h);trial.getPixels(p2,0,w,0,0,w,h);
                        if(!Arrays.equals(p1,p2))return false;
                    }
                }
            }
            return true;
        }finally{
            if(original!=null)original.recycle();if(trial!=null)trial.recycle();
        }
    }
    void draw(Canvas c,float[] vertices,Paint reference){
        // Pixel gate exercised software canvas only; never assume a GPU backend is equivalent.
        if(selected!=null&&!c.isHardwareAccelerated()){
            try{indexed(c,vertices,selected);return;}
            catch(RuntimeException e){
                selected=null;memo.invalidate(kind);Log.w("GembladeSparse","patch="+kind+" runtime fallback",e);
            }
        }
        c.drawBitmapMesh(image,nx,ny,vertices,0,null,0,reference);
    }
}
