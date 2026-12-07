package com.gemblade.skies;

import android.content.Context;
import android.graphics.*;
import android.text.Layout;
import android.text.StaticLayout;
import android.text.TextPaint;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.Button;

/** Live Thai labels and independently drawn gold icons, over existing stateful frames. */
final class TitleButton extends Button {
    private final boolean primary;
    private final int icon;
    private final Paint iconPaint=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final TextPaint labelPaint=new TextPaint(Paint.ANTI_ALIAS_FLAG|Paint.SUBPIXEL_TEXT_FLAG);
    private final Path symbol=new Path();
    private final Typeface face;
    private final Shader iconGold=new LinearGradient(0,-24,0,24,
        new int[]{0xfffff8cf,0xffffdb72,0xffe99b20,0xffffcb57,0xffa75a09},
        new float[]{0,.27f,.58f,.82f,1},Shader.TileMode.CLAMP);
    private StaticLayout labelLayout;
    private Shader textGold;
    private float requestedSize,iconSize,gap,labelWidth,groupLeft,labelTop;
    private float outline;
    private final Rect ink=new Rect();
    private float iconCenterY;

    TitleButton(Context context,String label,boolean primary,int icon){
        super(context);this.primary=primary;this.icon=icon;
        face=Typeface.createFromAsset(context.getAssets(),"fonts/Chonburi-Regular.ttf");
        setText(label);setAllCaps(false);setGravity(Gravity.CENTER);setTypeface(face);
        setTextColor(0xffffe5a1);
        setBackgroundTintList(null);
        setBackground(new PremiumStartFrame(context,primary?R.drawable.title_start_premium:R.drawable.title_secondary_premium));
        setMinWidth(0);setMinHeight(0);setMinimumWidth(0);setMinimumHeight(0);
        setPadding(0,0,0,0);setStateListAnimator(null);setSoundEffectsEnabled(false);
        setFocusable(true);setClickable(true);
        buildIcon();
    }

    private void buildIcon(){
        if(icon==3){ // beveled play triangle
            symbol.moveTo(-18,-23);symbol.quadTo(-21,-25,-21,-20);
            symbol.lineTo(-21,20);symbol.quadTo(-21,25,-16,22);
            symbol.lineTo(23,3);symbol.quadTo(28,0,23,-3);
            symbol.close();
        }else if(icon==1){ // eight-tooth gear with transparent bore
            for(int n=0;n<8;n++)for(int j=0;j<4;j++){
                double a=(n*45+j*11.25-22.5)*Math.PI/180;
                float r=(j==1||j==2)?24:17;
                float x=(float)Math.cos(a)*r,y=(float)Math.sin(a)*r;
                if(n==0&&j==0)symbol.moveTo(x,y);else symbol.lineTo(x,y);
            }
            symbol.close();symbol.addCircle(0,0,10,Path.Direction.CCW);
            symbol.setFillType(Path.FillType.EVEN_ODD);
        }else if(icon==2){ // circled serif information i
            symbol.addCircle(0,0,23,Path.Direction.CW);
            symbol.addCircle(0,0,18,Path.Direction.CCW);
            symbol.setFillType(Path.FillType.WINDING);
            symbol.addCircle(0,-11,3.8f,Path.Direction.CW);
            symbol.addRoundRect(-3.6f,-5,3.6f,13,1.3f,1.3f,Path.Direction.CW);
            symbol.addRoundRect(-6.5f,-5,3.6f,-2,1,1,Path.Direction.CW);
            symbol.addRoundRect(-6.5f,10,6.5f,14,1,1,Path.Direction.CW);
        }
    }

    void resize(float scale,float size){
        // Reference sizes: primary 82 -> 74; both secondary labels -> about 40.
        float next=size*scale*(primary?74f/82f:icon==1?40f/37f:40f/34f);
        if(requestedSize!=next){requestedSize=next;setTextSize(TypedValue.COMPLEX_UNIT_PX,next);labelLayout=null;}
    }

    @Override protected void onSizeChanged(int w,int h,int ow,int oh){
        super.onSizeChanged(w,h,ow,oh);labelLayout=null;
    }

    private void prepareLabel(){
        int w=getWidth(),h=getHeight();
        if(w<=0||h<=0)return;
        labelPaint.setTypeface(face);
        labelPaint.setTextScaleX(.95f);
        labelPaint.setStyle(Paint.Style.FILL);
        labelPaint.setShader(null);
        float size=Math.max(1,requestedSize);
        String text=getText().toString();
        // Measure visible Thai glyphs, including vowel and tone marks, not the full font line box.
        // The primary crest projects inward; reserve more vertical clearance there.
        float maxW=w*(primary?.68f:.76f),maxH=h*(primary?.36f:.45f);
        for(int i=0;i<24;i++){
            labelPaint.setTextSize(size);
            labelPaint.getTextBounds(text,0,text.length(),ink);
            labelWidth=(float)Math.ceil(Layout.getDesiredWidth(text,labelPaint))+2;
            iconSize=icon==0?0:Math.min(size*.88f,maxH*.90f);
            gap=icon==0?0:size*.27f;
            StaticLayout candidate=StaticLayout.Builder.obtain(text,0,text.length(),labelPaint,
                Math.max(1,(int)Math.ceil(labelWidth)+4)).setIncludePad(true)
                .setAlignment(Layout.Alignment.ALIGN_NORMAL).setMaxLines(1).build();
            labelLayout=candidate;
            outline=Math.max(.6f,size*.016f);
            float visualHeight=Math.max(ink.height()+outline*4f,iconSize+outline*3f);
            if(labelWidth+iconSize+gap+outline*4f<=maxW&&visualHeight<=maxH)break;
            size*=.95f;
        }
        float total=labelWidth+iconSize+gap;
        groupLeft=(w-total)*.5f;
        float baseline=labelLayout.getLineBaseline(0);
        // Optically align visible glyphs and icon, with a small downward bias away from the top crest.
        iconCenterY=h*.5f+(primary?h*.012f:0f);
        labelTop=iconCenterY-baseline-(ink.top+ink.bottom)*.5f;
        textGold=new LinearGradient(0,baseline-labelPaint.getTextSize()*.82f,0,
            baseline+labelPaint.getTextSize()*.22f,
            new int[]{0xfffffff1,0xffffe49a,0xffffbc38,0xffb86a10,0xffffd877},
            new float[]{0,.22f,.53f,.80f,1},Shader.TileMode.CLAMP);
    }

    private void drawIcon(Canvas c){
        if(icon==0||iconSize<=0)return;
        c.save();
        c.translate(groupLeft+iconSize*.5f,iconCenterY);
        float s=iconSize/50f;c.scale(s,s);
        iconPaint.setShader(null);iconPaint.setStyle(Paint.Style.FILL_AND_STROKE);
        iconPaint.setStrokeJoin(Paint.Join.ROUND);iconPaint.setStrokeWidth(2.6f);
        iconPaint.setColor(0xff4e2307);
        c.save();c.translate(0,2.5f);c.drawPath(symbol,iconPaint);c.restore();
        iconPaint.setColor(0xffa95b13);c.drawPath(symbol,iconPaint);
        iconPaint.setStyle(Paint.Style.FILL);iconPaint.setShader(iconGold);c.drawPath(symbol,iconPaint);
        iconPaint.setShader(null);iconPaint.setStyle(Paint.Style.STROKE);
        iconPaint.setStrokeWidth(1.15f);iconPaint.setColor(0xffffe9a8);c.drawPath(symbol,iconPaint);
        iconPaint.setStyle(Paint.Style.FILL);c.restore();
    }

    @Override protected void onDraw(Canvas c){
        // Text remains native Button text for accessibility; only its visual paint is custom.
        if(labelLayout==null)prepareLabel();
        if(labelLayout==null)return;
        c.save();
        if(!isEnabled()){c.saveLayerAlpha(0,0,getWidth(),getHeight(),120);}
        if(isPressed())c.translate(0,Math.max(1,outline*.8f));
        drawIcon(c);
        c.translate(groupLeft+iconSize+gap,labelTop);
        labelPaint.setShader(null);labelPaint.setStrokeJoin(Paint.Join.ROUND);
        labelPaint.setStyle(Paint.Style.FILL_AND_STROKE);labelPaint.setStrokeWidth(outline*2.0f);
        labelPaint.setColor(0xff422108);
        c.save();c.translate(0,outline*1.25f);labelLayout.draw(c);c.restore();
        labelPaint.setStrokeWidth(outline*1.3f);labelPaint.setColor(0xffad5a0c);labelLayout.draw(c);
        labelPaint.setStrokeWidth(outline*.55f);labelPaint.setColor(0xffffe6a0);labelLayout.draw(c);
        labelPaint.setStyle(Paint.Style.FILL);labelPaint.setShader(textGold);labelLayout.draw(c);
        labelPaint.setShader(null);labelPaint.setColor(0xffffffff);
        if(!isEnabled())c.restore();
        c.restore();
    }
}
