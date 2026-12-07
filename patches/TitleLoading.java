package com.gemblade.skies;

import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.*;
import android.widget.*;

/** Reference-inspired loading composition, sharing the approved title art; all text/progress live. */
final class TitleLoading extends FrameLayout {
    private final TextView heading,status,version;
    private final CrystalProgress progress;
    private final Button retry;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final Rect topSrc=new Rect(0,0,864,410),castSrc=new Rect(0,410,864,935),bottomSrc=new Rect(0,935,864,1536);
    private final RectF dst=new RectF(),panel=new RectF();
    private final CrystalFrame fallback=new CrystalFrame(false,true);
    private TitleLayout.Fit fit=new TitleLayout.Fit(0,0,0);
    private Bitmap scene,logo,frame;
    private int l,t,r,b,completed;
    private boolean failed,gateReady;
    private final int total;
    private final boolean gameMode;
    private GameLoadingAtmosphere gameFx;
    private boolean gameMotion,gameActive,fxScheduled;
    private long fxLastTick,fxPhaseMs,fxLastDraw=-1,fxFrames;
    private final Runnable fxTick=new Runnable(){public void run(){
        fxScheduled=false;if(!canAnimateGame())return;
        long now=android.os.SystemClock.uptimeMillis();
        fxPhaseMs+=Math.max(1,Math.min(100,now-fxLastTick));fxLastTick=now;
        invalidate();scheduleGameFx();
    }};
    TitleLoading(Context c){this(c,false);}
    TitleLoading(Context c,boolean gameMode){
        super(c);this.gameMode=gameMode;total=gameMode?3:TitleResources.TOTAL;setWillNotDraw(false);
        setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,new int[]{0xff081b42,0xff17467e,0xff081b42}));
        heading=text("กำลังโหลดทรัพยากร...",0xffffe8a7,true);addView(heading);
        status=text("กำลังเริ่มต้น (0%)",0xfff2f8ff,false);addView(status);
        progress=new CrystalProgress(c);progress.setMax(total);
        progress.setContentDescription("ความคืบหน้าการโหลดทรัพยากร 0%");addView(progress);
        version=text("เวอร์ชัน "+BuildConfig.VERSION_NAME,0xfff4f4ff,true);
        version.setBackground(new CrystalFrame(false,false));addView(version);if(gameMode)version.setVisibility(GONE);
        retry=new Button(c);retry.setText("ลองใหม่");retry.setAllCaps(false);
        retry.setTextColor(0xffffe6a0);retry.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        retry.setBackgroundTintList(null);
        retry.setBackground(new GateCrystal());retry.setStateListAnimator(null);
        retry.setMinWidth(0);retry.setMinHeight(0);retry.setMinimumWidth(0);retry.setMinimumHeight(0);
        retry.setPadding(0,0,0,0);retry.setGravity(Gravity.CENTER);retry.setIncludeFontPadding(false);
        retry.setShadowLayer(1.6f,0,1.2f,0xff071536);
        retry.setSoundEffectsEnabled(false);retry.setVisibility(GONE);addView(retry);
        setOnApplyWindowInsetsListener((v,in)->{
            if(Build.VERSION.SDK_INT>=30){android.graphics.Insets a=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());l=a.left;t=a.top;r=a.right;b=a.bottom;}
            else{l=in.getSystemWindowInsetLeft();t=in.getSystemWindowInsetTop();r=in.getSystemWindowInsetRight();b=in.getSystemWindowInsetBottom();
                if(Build.VERSION.SDK_INT>=28&&in.getDisplayCutout()!=null){DisplayCutout cut=in.getDisplayCutout();l=Math.max(l,cut.getSafeInsetLeft());t=Math.max(t,cut.getSafeInsetTop());r=Math.max(r,cut.getSafeInsetRight());b=Math.max(b,cut.getSafeInsetBottom());}}
            requestLayout();return in;
        });
    }
    private TextView text(String s,int color,boolean bold){
        TextView v=new TextView(getContext());v.setText(s);v.setTextColor(color);
        v.setGravity(Gravity.CENTER);v.setTypeface(Typeface.DEFAULT,bold?Typeface.BOLD:Typeface.NORMAL);
        v.setIncludeFontPadding(false);v.setShadowLayer(1.5f,0,1,0xff05122d);return v;
    }
    void artwork(Bitmap scene,Bitmap logo,Bitmap frame){this.scene=scene;this.logo=logo;this.frame=frame;invalidate();refreshGameFx();}
    void configureGameFx(Bitmap cloud,boolean motion,boolean active){
        if(!gameMode)return;
        gameFx=new GameLoadingAtmosphere(cloud);gameMotion=motion;gameActive=active;
        refreshGameFx();invalidate();
    }
    void setGameActive(boolean active){if(!gameMode)return;gameActive=active;refreshGameFx();}
    private boolean canAnimateGame(){
        return gameMode&&gameMotion&&gameActive&&gameFx!=null&&scene!=null&&
            isAttachedToWindow()&&getWindowVisibility()==VISIBLE;
    }
    private void scheduleGameFx(){
        if(fxScheduled||!canAnimateGame())return;
        fxScheduled=true;postDelayed(fxTick,33L);
    }
    private void refreshGameFx(){
        if(!gameMode)return;
        if(canAnimateGame()){
            if(!fxScheduled){fxLastTick=android.os.SystemClock.uptimeMillis();scheduleGameFx();}
        }else stopGameFx();
    }
    private void stopGameFx(){
        if(fxScheduled){removeCallbacks(fxTick);fxScheduled=false;
            if(fxFrames>0)android.util.Log.i("GembladeGameFx","stopped frames="+fxFrames+" phase_ms="+fxPhaseMs);
        }
        fxLastTick=0;
    }
    @Override protected void onAttachedToWindow(){super.onAttachedToWindow();refreshGameFx();}
    @Override protected void onDetachedFromWindow(){if(gameMode)stopGameFx();super.onDetachedFromWindow();}
    @Override protected void onWindowVisibilityChanged(int visibility){super.onWindowVisibilityChanged(visibility);refreshGameFx();}
    private void drawGameScene(Canvas c){
        // User source is 702x1536. Keep the entire supplied composition visible,
        // including the bridge and foreground; no cropping or synthetic tiles.
        dst.set(0,0,getWidth(),getHeight());c.drawBitmap(scene,null,dst,p);
        if(gameFx!=null&&gameMotion){
            c.save();c.scale(getWidth()/702f,getHeight()/1536f);
            gameFx.draw(c,fxPhaseMs*.001f);c.restore();
            if(canAnimateGame()&&fxPhaseMs>0&&fxLastDraw!=fxPhaseMs){
                fxLastDraw=fxPhaseMs;fxFrames++;
                if(fxFrames<=2)android.util.Log.i("GembladeGameFx","frame="+fxFrames+" phase_ms="+fxPhaseMs);
            }
        }
    }
    private RectF area(float left,float top,float right,float bottom){return new RectF(panel.left+panel.width()*left,panel.top+panel.height()*top,panel.left+panel.width()*right,panel.top+panel.height()*bottom);}
    // Only the post-load confirmation uses the raised, tighter layout.
    private RectF headingBounds(){return gateReady?area(.15f,.29f,.85f,.43f):area(.15f,.31f,.85f,.47f);}
    private RectF statusBounds(){return gateReady?area(.14f,.43f,.86f,.53f):area(.14f,.46f,.86f,.62f);}
    private RectF actionBounds(){return gateReady?area(.25f,.55f,.75f,.73f):area(.25f,.625f,.75f,.805f);}
    private RectF versionBounds(){TitleLayout.Box q=fit.map(TitleLayout.VERSION);return new RectF(q.left(),q.top(),q.right(),q.bottom());}
    @Override protected void onMeasure(int ws,int hs){
        int w=MeasureSpec.getSize(ws),h=MeasureSpec.getSize(hs);setMeasuredDimension(w,h);
        fit=TitleLayout.fit(w,h,l,t,r,b);float s=fit.scale();
        // Bottom anchored to the safe scene edge; no overlap with cast or navigation.
        panel.set(fit.x()+60*s,fit.y()+1035*s+fit.extraY(),fit.x()+804*s,fit.y()+1405*s+fit.extraY());
        heading.setTextSize(TypedValue.COMPLEX_UNIT_PX,(gateReady?32:34)*s);status.setTextSize(TypedValue.COMPLEX_UNIT_PX,(gateReady?20:22)*s);
        version.setTextSize(TypedValue.COMPLEX_UNIT_PX,21*s);retry.setTextSize(TypedValue.COMPLEX_UNIT_PX,(gateReady?26:28)*s);
        measureAt(heading,headingBounds());measureAt(status,statusBounds());
        measureAt(progress,area(.15f,.635f,.85f,.795f));measureAt(retry,actionBounds());measureAt(version,versionBounds());
    }
    private void measureAt(View v,RectF q){v.measure(MeasureSpec.makeMeasureSpec(Math.max(0,Math.round(q.right)-Math.round(q.left)),MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(Math.max(0,Math.round(q.bottom)-Math.round(q.top)),MeasureSpec.EXACTLY));}
    private void place(View v,RectF q){v.layout(Math.round(q.left),Math.round(q.top),Math.round(q.right),Math.round(q.bottom));}
    @Override protected void onLayout(boolean changed,int left,int top,int right,int bottom){
        place(heading,headingBounds());place(status,statusBounds());
        place(progress,area(.15f,.635f,.85f,.795f));place(retry,actionBounds());place(version,versionBounds());
    }
    @Override protected void onDraw(Canvas c){
        super.onDraw(c);
        if(scene!=null&&fit.scale()>0&&gameMode){drawGameScene(c);}
        else if(scene!=null&&fit.scale()>0){
            // Match the title scene's three-band fit; preserve cast proportions at every aspect ratio.
            float scale=getWidth()/864f;
            int height=Math.round(525*scale);
            int a=Math.max(0,Math.min(getHeight()-height,Math.round(fit.y()+672.5f*fit.scale()-height*.5f))),end=a+height;
            dst.set(0,0,getWidth(),a);c.drawBitmap(scene,topSrc,dst,p);
            dst.set(0,a,getWidth(),end);c.drawBitmap(scene,castSrc,dst,p);
            dst.set(0,end,getWidth(),getHeight());c.drawBitmap(scene,bottomSrc,dst,p);
        }
        if(logo!=null&&fit.scale()>0){
            TitleLayout.Box q=fit.map(TitleLayout.LOGO);
            float s=Math.min(q.width()/logo.getWidth(),q.height()/logo.getHeight()),w=logo.getWidth()*s,h=logo.getHeight()*s;
            dst.set(q.left()+(q.width()-w)/2,q.top()+(q.height()-h)/2,q.left()+(q.width()+w)/2,q.top()+(q.height()+h)/2);
            c.drawBitmap(logo,null,dst,p);
        }
        if(frame!=null)c.drawBitmap(frame,null,panel,p);
        else{fallback.setBounds(Math.round(panel.left),Math.round(panel.top),Math.round(panel.right),Math.round(panel.bottom));fallback.draw(c);}
    }
    void update(int done,String label){
        if(failed)return;completed=Math.max(completed,Math.min(done,total));
        int percent=completed*100/total;
        status.setText(label+" ("+percent+"%)");progress.setProgress(completed);
        progress.setContentDescription("ความคืบหน้าการโหลดทรัพยากร "+percent+"%");progress.invalidate();
    }
    void fail(Runnable again){
        failed=true;heading.setText("โหลดทรัพยากรไม่สำเร็จ");status.setText("กรุณาลองใหม่");
        progress.setVisibility(GONE);retry.setVisibility(VISIBLE);retry.setOnClickListener(v->again.run());
    }
    void finishGameGate(Runnable close){
        if(!gameMode)throw new IllegalStateException("Not game loading");
        update(total,"เตรียมฉากเรียบร้อย");
        heading.setText("เตรียมฉากเรียบร้อย");
        status.setText("หน้าถัดไปยังไม่เปิดใช้งาน");
        progress.setVisibility(GONE);retry.setText("ตกลง");retry.setVisibility(VISIBLE);
        gateReady=true;retry.setOnClickListener(v->close.run());requestLayout();invalidate();
        if(BuildConfig.DEBUG)((GateCrystal)retry.getBackground()).verifyRaster();
    }
    /** Compact action jewel: no oversized crest, no text baked into artwork. */
    private static final class GateCrystal extends android.graphics.drawable.Drawable{
        private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        private int alpha=255;
        private boolean pressed,enabled=true;
        private static Path hex(float x,float y,float r,float b,float cut){
            Path path=new Path();path.moveTo(x+cut,y);path.lineTo(r-cut,y);
            path.lineTo(r,(y+b)*.5f);path.lineTo(r-cut,b);path.lineTo(x+cut,b);
            path.lineTo(x,(y+b)*.5f);path.close();return path;
        }
        private void reset(){paint.setShader(null);paint.setColor(Color.WHITE);paint.setAlpha(alpha);paint.setStyle(Paint.Style.FILL);}
        private void fill(Canvas c,Path shape,float top,float bottom,int... colors){
            reset();paint.setShader(new LinearGradient(0,top,0,bottom,colors,null,Shader.TileMode.CLAMP));
            c.drawPath(shape,paint);reset();
        }
        private void line(Canvas c,Path shape,int color,float width){
            reset();paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(width);
            paint.setColor(color);paint.setAlpha(alpha*Color.alpha(color)/255);c.drawPath(shape,paint);reset();
        }
        @Override public void draw(Canvas c){
            Rect b=getBounds();float w=b.width(),h=b.height();if(w<8||h<8)return;
            c.save();c.translate(b.left,b.top);
            float inset=h*.10f,cut=h*.47f;
            Path outer=hex(1,h*.045f,w-1,h*.955f,cut);
            fill(c,outer,0,h,0xfffff6d3,0xffffcf65,0xff955411,0xffefbb57,0xffffe5a0,0xff84460d);
            line(c,hex(inset*.48f,inset*.66f,w-inset*.48f,h-inset*.66f,cut*.94f),0xffffedb5,Math.max(1,h*.023f));
            float l=inset*1.3f,t=inset*1.28f,r=w-l,bottom=h-t;
            Path inner=hex(l,t,r,bottom,cut*.78f);
            if(!enabled)fill(c,inner,t,bottom,0xff466079,0xff213650,0xff142437);
            else if(pressed)fill(c,inner,t,bottom,0xff2bd8ff,0xff0864bc,0xff06235e,0xff138ed5,0xff44e8ff);
            else fill(c,inner,t,bottom,0xffa4f7ff,0xff25bffd,0xff0858bf,0xff071e70,0xff0877d4,0xff5cefff);
            c.save();c.clipPath(inner);
            if(enabled){
                float mid=(t+bottom)*.5f,facet=h*.61f;
                Path f=new Path();f.moveTo(l,t);f.lineTo(l+facet,t);f.lineTo(l+facet*.62f,mid);f.lineTo(l,bottom);f.close();
                Path g=new Path();g.moveTo(r,t);g.lineTo(r-facet,t);g.lineTo(r-facet*.62f,mid);g.lineTo(r,bottom);g.close();
                reset();paint.setColor(0x776ef8ff);paint.setAlpha(alpha*119/255);c.drawPath(f,paint);c.drawPath(g,paint);
            }
            c.restore();line(c,inner,enabled?0xff90eaff:0xff8295a4,Math.max(1,h*.02f));
            c.restore();reset();
        }
        @Override public boolean isStateful(){return true;}
        @Override protected boolean onStateChange(int[] states){
            boolean p=false,e=false;
            for(int state:states){if(state==android.R.attr.state_pressed)p=true;if(state==android.R.attr.state_enabled)e=true;}
            if(p==pressed&&e==enabled)return false;pressed=p;enabled=e;invalidateSelf();return true;
        }
        @Override public void setAlpha(int a){alpha=a;invalidateSelf();}
        @Override public void setColorFilter(ColorFilter f){paint.setColorFilter(f);invalidateSelf();}
        @Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}
        void verifyRaster(){
            GateCrystal sample=new GateCrystal();
            Bitmap image=Bitmap.createBitmap(372,67,Bitmap.Config.ARGB_8888);
            try{
                sample.setBounds(0,0,372,67);sample.setState(new int[]{android.R.attr.state_enabled});
                Canvas canvas=new Canvas(image);int[] first=new int[372*67],again=new int[first.length];
                sample.draw(canvas);image.getPixels(first,0,372,0,0,372,67);
                image.eraseColor(Color.TRANSPARENT);sample.draw(canvas);image.getPixels(again,0,372,0,0,372,67);
                if(!java.util.Arrays.equals(first,again))throw new AssertionError("Gate crystal paint state leaked");
                int gold=0,cyan=0;
                for(int px:first){
                    if(Color.alpha(px)<240)continue;
                    int r=Color.red(px),g=Color.green(px),b=Color.blue(px);
                    if(r>170&&g>95&&r-b>60)gold++;
                    if(g>140&&b>175&&b-r>55)cyan++;
                }
                if(gold<300||cyan<300)throw new AssertionError("Gate crystal highlights missing");
                sample.setState(new int[]{android.R.attr.state_enabled,android.R.attr.state_pressed});
                image.eraseColor(Color.TRANSPARENT);sample.draw(canvas);image.getPixels(again,0,372,0,0,372,67);
                if(java.util.Arrays.equals(first,again))throw new AssertionError("Gate pressed state missing");
                android.util.Log.i("GembladeGateArt","PASS compact=372x67 gold="+gold+" cyan="+cyan+" repeat=equal pressed=distinct");
            }finally{image.recycle();}
        }
    }
    /** Debug-only regression test at the actual loading capture milestone. */
    void verifyProgressRaster(){progress.verifyRaster();}
    /** Native progress semantics with original blue crystal and gold bevel geometry. */
    private static final class CrystalProgress extends ProgressBar{
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        CrystalProgress(Context c){super(c,null,android.R.attr.progressBarStyleHorizontal);setIndeterminate(false);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_YES);}
        private Path hex(float l,float t,float r,float b,float cut){
            Path a=new Path();a.moveTo(l+cut,t);a.lineTo(r-cut,t);a.lineTo(r,(t+b)/2);
            a.lineTo(r-cut,b);a.lineTo(l+cut,b);a.lineTo(l,(t+b)/2);a.close();return a;
        }
        private void opaque(){
            p.setShader(null);p.setColor(Color.WHITE);p.setAlpha(255);p.setStyle(Paint.Style.FILL);
        }
        private void fill(Canvas c,Path path,float top,float bottom,int... colors){
            // A shader is modulated by Paint alpha. Never inherit translucent facet alpha.
            opaque();p.setShader(new LinearGradient(0,top,0,bottom,colors,null,Shader.TileMode.CLAMP));
            c.drawPath(path,p);opaque();
        }
        private void outline(Canvas c,Path path,int color,float width){
            opaque();p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(width);p.setColor(color);
            c.drawPath(path,p);opaque();
        }
        @Override protected synchronized void onDraw(Canvas c){
            drawCrystal(c,getWidth(),getHeight(),getProgress()/Math.max(1f,getMax()));
        }
        private void drawCrystal(Canvas c,float w,float h,float fraction){
            if(w<2||h<2)return;
            opaque();
            float edge=Math.max(1,h*.085f),cut=h*.49f;
            Path shadow=hex(0,h*.055f,w,h,cut);
            p.setColor(0xc507122d);c.drawPath(shadow,p);opaque();
            Path outer=hex(.8f,.8f,w-.8f,h*.94f,cut);
            fill(c,outer,0,h*.94f,0xfffffbe0,0xffffdd88,0xff9a5c15,0xffe6ad4a,0xffffedaf,0xff88500e);
            Path bevel=hex(edge*.62f,edge*.60f,w-edge*.62f,h*.94f-edge*.60f,cut*.94f);
            outline(c,bevel,0xffffe9a5,Math.max(1,h*.026f));
            float top=edge*1.42f,bottom=h*.94f-edge*1.42f,left=edge*1.38f,right=w-edge*1.38f;
            Path track=hex(left,top,right,bottom,cut*.76f);
            fill(c,track,top,bottom,0xff061430,0xff0c4b93,0xff09265e,0xff071a43);
            outline(c,track,0xff3d83bd,Math.max(1,h*.018f));
            float x0=left+edge*.65f,x1=right-edge*.65f,y0=top+edge*.40f,y1=bottom-edge*.40f;
            float end=x0+(x1-x0)*Math.max(0,Math.min(1,fraction));
            if(end>x0){
                c.save();c.clipPath(track);
                float gemCut=Math.min((y1-y0)*.51f,(end-x0)*.49f);
                Path gem=hex(x0,y0,end,y1,gemCut);
                // A luminous inner jewel against a fully opaque dark track.
                fill(c,gem,y0,y1,0xffe1ffff,0xff36f6ff,0xff05c6f7,0xff007bdb,0xff20d6ff,0xffa2ffff);
                c.save();c.clipPath(gem);
                float mid=(y0+y1)*.5f;
                p.setColor(0x4ce1ffff);c.drawRect(x0,y0,end,y0+(y1-y0)*.24f,p);
                Path facet=new Path();facet.moveTo(end-gemCut,y0);facet.lineTo(end,mid);facet.lineTo(end-gemCut,y1);facet.lineTo(end-gemCut*1.7f,mid);facet.close();
                p.setColor(0x77a5ffff);c.drawPath(facet,p);
                Path base=new Path();base.moveTo(x0+gemCut,y1);base.lineTo(end-gemCut,y1);base.lineTo(end-gemCut*1.7f,mid);base.lineTo(x0+gemCut*1.7f,mid);base.close();
                p.setColor(0x33004aa0);c.drawPath(base,p);c.restore();
                outline(c,gem,0xffa9faff,Math.max(1,h*.024f));c.restore();
            }
            opaque();
        }
        void verifyRaster(){
            if(!BuildConfig.DEBUG)return;
            final int w=640,h=72;Bitmap b=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
            try{
                Canvas c=new Canvas(b);
                int[] first=new int[w*h],second=new int[w*h];
                for(float fraction:new float[]{0f,1f/27f,18f/27f,1f}){
                    b.eraseColor(0xff27164f);drawCrystal(c,w,h,fraction);b.getPixels(first,0,w,0,0,w,h);
                    b.eraseColor(0xff27164f);drawCrystal(c,w,h,fraction);b.getPixels(second,0,w,0,0,w,h);
                    if(!java.util.Arrays.equals(first,second))throw new AssertionError("Loading paint state leaked");
                    int cyan=0,gold=0;
                    for(int y=8;y<h-8;y++)for(int x=45;x<w-45;x++){
                        int pixel=first[y*w+x],r=Color.red(pixel),g=Color.green(pixel),blue=Color.blue(pixel);
                        if(g>145&&blue>180&&blue-r>60)cyan++;
                        if(r>180&&g>100&&r-blue>65)gold++;
                    }
                    if(fraction==0&&cyan>100)throw new AssertionError("Empty bar contains fill");
                    if(fraction==18f/27f&&cyan<6000)throw new AssertionError("Crystal fill too dim");
                    if(fraction==1&&cyan<10000)throw new AssertionError("Full bar too dim");
                    if(gold<500)throw new AssertionError("Gold bevel too dim");
                    android.util.Log.i("GembladeLoadingArt","fraction="+fraction+" cyan="+cyan+" gold="+gold+" repeat=equal");
                }
            }finally{b.recycle();}
        }
    }
}
