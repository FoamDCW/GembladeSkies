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
    private boolean failed;
    TitleLoading(Context c){
        super(c);setWillNotDraw(false);
        setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,new int[]{0xff081b42,0xff17467e,0xff081b42}));
        heading=text("กำลังโหลดทรัพยากร...",0xffffe8a7,true);addView(heading);
        status=text("กำลังเริ่มต้น (0%)",0xfff2f8ff,false);addView(status);
        progress=new CrystalProgress(c);progress.setMax(TitleResources.TOTAL);
        progress.setContentDescription("ความคืบหน้าการโหลดทรัพยากร 0%");addView(progress);
        version=text("เวอร์ชัน "+BuildConfig.VERSION_NAME,0xfff4f4ff,true);
        version.setBackground(new CrystalFrame(false,false));addView(version);
        retry=new Button(c);retry.setText("ลองใหม่");retry.setAllCaps(false);
        retry.setTextColor(0xffffe6a0);retry.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        retry.setBackground(new CrystalFrame(false,true));retry.setVisibility(GONE);addView(retry);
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
    void artwork(Bitmap scene,Bitmap logo,Bitmap frame){this.scene=scene;this.logo=logo;this.frame=frame;invalidate();}
    private RectF area(float left,float top,float right,float bottom){return new RectF(panel.left+panel.width()*left,panel.top+panel.height()*top,panel.left+panel.width()*right,panel.top+panel.height()*bottom);}
    private RectF versionBounds(){TitleLayout.Box q=fit.map(TitleLayout.VERSION);return new RectF(q.left(),q.top(),q.right(),q.bottom());}
    @Override protected void onMeasure(int ws,int hs){
        int w=MeasureSpec.getSize(ws),h=MeasureSpec.getSize(hs);setMeasuredDimension(w,h);
        fit=TitleLayout.fit(w,h,l,t,r,b);float s=fit.scale();
        // Bottom anchored to the safe scene edge; no overlap with cast or navigation.
        panel.set(fit.x()+60*s,fit.y()+1035*s+fit.extraY(),fit.x()+804*s,fit.y()+1405*s+fit.extraY());
        heading.setTextSize(TypedValue.COMPLEX_UNIT_PX,34*s);status.setTextSize(TypedValue.COMPLEX_UNIT_PX,22*s);
        version.setTextSize(TypedValue.COMPLEX_UNIT_PX,21*s);retry.setTextSize(TypedValue.COMPLEX_UNIT_PX,26*s);
        measureAt(heading,area(.15f,.31f,.85f,.47f));measureAt(status,area(.14f,.46f,.86f,.62f));
        measureAt(progress,area(.12f,.63f,.88f,.80f));measureAt(retry,area(.25f,.61f,.75f,.81f));measureAt(version,versionBounds());
    }
    private void measureAt(View v,RectF q){v.measure(MeasureSpec.makeMeasureSpec(Math.max(0,Math.round(q.right)-Math.round(q.left)),MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(Math.max(0,Math.round(q.bottom)-Math.round(q.top)),MeasureSpec.EXACTLY));}
    private void place(View v,RectF q){v.layout(Math.round(q.left),Math.round(q.top),Math.round(q.right),Math.round(q.bottom));}
    @Override protected void onLayout(boolean changed,int left,int top,int right,int bottom){
        place(heading,area(.15f,.31f,.85f,.47f));place(status,area(.14f,.46f,.86f,.62f));
        place(progress,area(.12f,.63f,.88f,.80f));place(retry,area(.25f,.61f,.75f,.81f));place(version,versionBounds());
    }
    @Override protected void onDraw(Canvas c){
        super.onDraw(c);
        if(scene!=null&&fit.scale()>0){
            // Match the title scene's three-band fit; preserve cast proportions at every aspect ratio.
            float scale=getWidth()/864f;
            int height=Math.round(525*scale);
            int a=Math.max(0,Math.min(getHeight()-height,Math.round(fit.y()+672.5f*fit.scale()-height*.5f))),end=a+height;
            dst.set(0,0,getWidth(),a);c.drawBitmap(scene,topSrc,dst,p);
            dst.set(0,a,getWidth(),end);c.drawBitmap(scene,castSrc,dst,p);
            dst.set(0,end,getWidth(),getHeight());c.drawBitmap(scene,bottomSrc,dst,p);
            TitleLayout.Box q=fit.map(TitleLayout.LOGO);
            float s=Math.min(q.width()/logo.getWidth(),q.height()/logo.getHeight()),w=logo.getWidth()*s,h=logo.getHeight()*s;
            dst.set(q.left()+(q.width()-w)/2,q.top()+(q.height()-h)/2,q.left()+(q.width()+w)/2,q.top()+(q.height()+h)/2);
            c.drawBitmap(logo,null,dst,p);
        }
        if(frame!=null)c.drawBitmap(frame,null,panel,p);
        else{fallback.setBounds(Math.round(panel.left),Math.round(panel.top),Math.round(panel.right),Math.round(panel.bottom));fallback.draw(c);}
    }
    void update(int done,String label){
        if(failed)return;completed=Math.max(completed,Math.min(done,TitleResources.TOTAL));
        int percent=completed*100/TitleResources.TOTAL;
        status.setText(label+" ("+percent+"%)");progress.setProgress(completed);
        progress.setContentDescription("ความคืบหน้าการโหลดทรัพยากร "+percent+"%");progress.invalidate();
    }
    void fail(Runnable again){
        failed=true;heading.setText("โหลดทรัพยากรไม่สำเร็จ");status.setText("กรุณาลองใหม่");
        progress.setVisibility(GONE);retry.setVisibility(VISIBLE);retry.setOnClickListener(v->again.run());
    }
    /** Native progress semantics with original blue crystal and gold bevel geometry. */
    private static final class CrystalProgress extends ProgressBar{
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        CrystalProgress(Context c){super(c,null,android.R.attr.progressBarStyleHorizontal);setIndeterminate(false);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_YES);}
        private Path hex(float l,float t,float r,float b,float cut){Path a=new Path();a.moveTo(l+cut,t);a.lineTo(r-cut,t);a.lineTo(r,(t+b)/2);a.lineTo(r-cut,b);a.lineTo(l+cut,b);a.lineTo(l,(t+b)/2);a.close();return a;}
        private void fill(Canvas c,Path path,float top,float bottom,int... colors){p.setShader(new LinearGradient(0,top,0,bottom,colors,null,Shader.TileMode.CLAMP));c.drawPath(path,p);p.setShader(null);}
        @Override protected synchronized void onDraw(Canvas c){
            float w=getWidth(),h=getHeight();if(w<2||h<2)return;
            float edge=Math.max(1,h*.075f),cut=h*.48f;
            fill(c,hex(0,0,w,h,cut),0,h,0xfffff6c5,0xffe8b34b,0xff87500e,0xfff7d67e,0xff9b5a13);
            Path track=hex(edge,edge,w-edge,h-edge,cut*.86f);
            fill(c,track,edge,h-edge,0xff061938,0xff0c3a83,0xff061840);
            float x0=edge*2,x1=w-edge*2,y0=edge*2,y1=h-edge*2;
            float end=x0+(x1-x0)*getProgress()/Math.max(1f,getMax());
            if(end>x0){
                c.save();c.clipPath(track);
                Path gem=hex(x0,y0,end,y1,Math.min(h*.29f,(end-x0)*.49f));
                fill(c,gem,y0,y1,0xffd6ffff,0xff42f1ff,0xff00a3eb,0xff0070d3,0xff70f8ff);
                c.clipPath(gem);p.setColor(0x65d6ffff);c.drawRect(x0,y0,end,y0+(y1-y0)*.23f,p);
                p.setColor(0x44003991);c.drawRect(x0,y0+(y1-y0)*.72f,end,y1,p);c.restore();
            }
        }
    }
}
