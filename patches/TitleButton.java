package com.gemblade.skies;

import android.content.Context;
import android.graphics.*;
import android.text.Layout;
import android.text.StaticLayout;
import android.text.TextPaint;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.Button;

/** Centered, text-only gold Thai labels over existing stateful frames. */
final class TitleButton extends Button {
    private final boolean primary;
    private final TextPaint labelPaint=new TextPaint(Paint.ANTI_ALIAS_FLAG|Paint.SUBPIXEL_TEXT_FLAG);
    private final Typeface face;
    private StaticLayout labelLayout;
    private Shader textGold;
    private float requestedSize,labelWidth,labelLeft,labelTop;
    private float outline;
    private final Rect ink=new Rect();
    private final Rect secondaryInk=new Rect(),scratchInk=new Rect();
    private int secondaryWidth;

    // Both secondary buttons use the same measured width (rounding can differ by 1 px).
    void setSecondaryWidth(int width){
        if(primary)return;
        if(secondaryWidth!=width){secondaryWidth=width;labelLayout=null;invalidate();}
    }

    private float measureSecondaryPair(float size){
        labelPaint.setTextSize(size);
        labelPaint.getTextBounds("ตั้งค่า",0,"ตั้งค่า".length(),secondaryInk);
        labelPaint.getTextBounds("ข้อมูลเกม",0,"ข้อมูลเกม".length(),scratchInk);
        secondaryInk.union(scratchInk);
        return (float)Math.ceil(Math.max(Layout.getDesiredWidth("ตั้งค่า",labelPaint),Layout.getDesiredWidth("ข้อมูลเกม",labelPaint)))+2;
    }

    TitleButton(Context context,String label,boolean primary){
        super(context);this.primary=primary;
        face=Typeface.create(Typeface.DEFAULT,Typeface.BOLD);
        setText(label);setAllCaps(false);setGravity(Gravity.CENTER);setTypeface(face);
        setTextColor(0xffffe5a1);
        setBackgroundTintList(null);
        setBackground(new PremiumStartFrame(context,primary?R.drawable.title_start_premium:R.drawable.title_secondary_premium));
        setMinWidth(0);setMinHeight(0);setMinimumWidth(0);setMinimumHeight(0);
        setPadding(0,0,0,0);setStateListAnimator(null);setSoundEffectsEnabled(false);
        setFocusable(true);setClickable(true);
    }

    void resize(float scale,float size){
        // Preserve the primary nominal size; both secondary labels use 34 reference px.
        float next=scale*(primary?size*74f/82f:34f);
        if(requestedSize!=next){requestedSize=next;setTextSize(TypedValue.COMPLEX_UNIT_PX,next);labelLayout=null;}
    }

    @Override protected void onSizeChanged(int w,int h,int ow,int oh){
        super.onSizeChanged(w,h,ow,oh);labelLayout=null;
    }

    private void prepareLabel(){
        int w=getWidth(),h=getHeight();
        if(w<=0||h<=0)return;
        labelPaint.setTypeface(face);
        labelPaint.setTextScaleX(1f);
        labelPaint.setStyle(Paint.Style.FILL);
        labelPaint.setShader(null);
        float size=Math.max(1,requestedSize);
        String text=getText().toString();
        // Measure visible Thai glyphs, including vowel and tone marks, not the full font line box.
        // The primary crest projects inward; reserve more vertical clearance there.
        float maxW=(primary||secondaryWidth<=0?w:secondaryWidth)*(primary?.68f:.76f),maxH=h*(primary?.36f:.38f);
        for(int i=0;i<24;i++){
            labelPaint.setTextSize(size);
            labelPaint.getTextBounds(text,0,text.length(),ink);
            labelWidth=(float)Math.ceil(Layout.getDesiredWidth(text,labelPaint))+2;
            StaticLayout candidate=StaticLayout.Builder.obtain(text,0,text.length(),labelPaint,
                Math.max(1,(int)Math.ceil(labelWidth)+4)).setIncludePad(true)
                .setAlignment(Layout.Alignment.ALIGN_NORMAL).setMaxLines(1).build();
            labelLayout=candidate;
            outline=Math.max(.6f,size*.016f);
            float fitWidth=primary?labelWidth:measureSecondaryPair(size);
            float visualHeight=(primary?ink.height():secondaryInk.height())+outline*4f;
            if(fitWidth+outline*4f<=maxW&&visualHeight<=maxH)break;
            size*=.95f;
        }
        // Center the visible Thai ink itself, not the former icon-and-label group.
        labelLeft=w*.5f-(ink.left+ink.right)*.5f;
        float baseline=labelLayout.getLineBaseline(0);
        float centerY=h*.5f+(primary?h*.012f:0f);
        Rect verticalInk=primary?ink:secondaryInk;
        // Equal secondary font size and shared ink extents give an identical absolute baseline.
        // Thai upper marks and descenders may extend differently; never center each word vertically.
        labelTop=centerY-baseline-(verticalInk.top+verticalInk.bottom)*.5f;
        textGold=new LinearGradient(0,baseline-labelPaint.getTextSize()*.82f,0,
            baseline+labelPaint.getTextSize()*.22f,
            new int[]{0xfffffff1,0xffffe49a,0xffffbc38,0xffb86a10,0xffffd877},
            new float[]{0,.22f,.53f,.80f,1},Shader.TileMode.CLAMP);
    }

    @Override protected void onDraw(Canvas c){
        // Text remains native Button text for accessibility; only its visual paint is custom.
        if(labelLayout==null)prepareLabel();
        if(labelLayout==null)return;
        c.save();
        if(!isEnabled()){c.saveLayerAlpha(0,0,getWidth(),getHeight(),120);}
        if(isPressed())c.translate(0,Math.max(1,outline*.8f));
        c.translate(labelLeft,labelTop);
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
