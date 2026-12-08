package com.gemblade.skies;

import android.content.Context;
import android.graphics.*;
import android.os.SystemClock;
import android.view.View;

/** Independent decorative overlay. The actual native Button owns input and accessibility. */
final class CharacterStartEffect extends View {
    static final long DURATION_MS=780L;
    private static final String TAG="GembladeCharacterStart";
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path rim=new Path(), blade=new Path(), facet=new Path();
    private final RectF guard=new RectF(37,61,63,68), grip=new RectF(46,68,54,91);
    private long started,lastFrame,firstFrameDelay,maxFrameGap;
    private float buttonTop,buttonHeight,bevel,inset;
    private int frames;
    private boolean running;
    private Runnable completion;
    private final Runnable finish=()->complete(false);

    CharacterStartEffect(Context c){
        super(c);
        setClickable(false);setFocusable(false);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        blade.moveTo(50,4);blade.lineTo(59,18);blade.lineTo(57,60);blade.lineTo(43,60);blade.lineTo(41,18);blade.close();
        facet.moveTo(50,4);facet.lineTo(50,60);facet.lineTo(43,60);facet.lineTo(41,18);facet.close();
    }

    void play(boolean motion,Runnable done){
        if(running)return;
        frames=0;lastFrame=0;firstFrameDelay=0;maxFrameGap=0;started=SystemClock.uptimeMillis();completion=done;
        android.util.Log.i(TAG,"started motion="+motion);
        if(!motion){complete(false);return;}
        running=true;invalidate();postDelayed(finish,DURATION_MS);
    }
    void cancel(){if(running)complete(true);}
    private void complete(boolean cancelled){
        removeCallbacks(finish);
        Runnable done=completion;completion=null;running=false;
        invalidate();
        if(done==null)return;
        android.util.Log.i(TAG,"completed cancelled="+cancelled+" frames="+frames+" elapsed_ms="+(SystemClock.uptimeMillis()-started));
        android.util.Log.i(TAG,"timing first_frame_ms="+firstFrameDelay+" max_gap_ms="+maxFrameGap+" frames="+frames);
        done.run();
    }
    @Override protected void onDetachedFromWindow(){cancel();super.onDetachedFromWindow();}

    @Override protected void onSizeChanged(int w,int h,int oldw,int oldh){
        super.onSizeChanged(w,h,oldw,oldh);
        buttonTop=h*(26f/172f);buttonHeight=h-buttonTop;
        inset=buttonHeight*.09f;bevel=buttonHeight*.23f;
        rim.reset();rim.moveTo(bevel,buttonTop+inset);rim.lineTo(w-bevel,buttonTop+inset);
        rim.lineTo(w-inset,buttonTop+buttonHeight*.5f);rim.lineTo(w-bevel,h-inset);
        rim.lineTo(bevel,h-inset);rim.lineTo(inset,buttonTop+buttonHeight*.5f);rim.close();
    }
    @Override protected void onDraw(Canvas c){
        super.onDraw(c);
        if(getWidth()==0||getHeight()==0)return;
        float w=getWidth(),h=getHeight();
        float t=running?Math.min(1f,(SystemClock.uptimeMillis()-started)/(float)DURATION_MS):0f;
        float envelope=running?(float)Math.sin(Math.PI*t):0f;
        if(running){
            long now=SystemClock.uptimeMillis();
            if(frames==0)firstFrameDelay=now-started;
            else maxFrameGap=Math.max(maxFrameGap,now-lastFrame);
            lastFrame=now;frames++;
            // Rim geometry is cached on layout. Gold bloom stays inside the button.
            p.setStyle(Paint.Style.STROKE);p.setStrokeJoin(Paint.Join.ROUND);
            for(int i=3;i>=1;i--){
                p.setColor(0xffffa72e);p.setAlpha((int)(envelope*(48+(3-i)*28)));
                p.setStrokeWidth(buttonHeight*(.025f+i*.028f));c.drawPath(rim,p);
            }
            p.setColor(0xffffe6a3);p.setAlpha((int)(235*envelope));
            p.setStrokeWidth(buttonHeight*.025f);c.drawPath(rim,p);
            p.setStyle(Paint.Style.FILL);
            // Traveling highlights and restrained sparkles near the upper/lower edges.
            for(int i=0;i<6;i++){
                float u=(t*1.15f+i/6f)%1f;
                float x=bevel+(w-2*bevel)*u, y=i%2==0?buttonTop+inset:h-inset;
                float radius=buttonHeight*(.018f+.012f*envelope);
                p.setColor(0xffffd66b);p.setAlpha((int)(200*envelope));
                c.drawCircle(x,y,radius,p);
            }
        }
        p.setAlpha(255);p.setStyle(Paint.Style.FILL);
        // Both swords pivot independently, meet at the gold crest, then settle.
        float spread=running?(float)(Math.sin(Math.PI*t)*22f*Math.cos(t*Math.PI*1.35)):0f;
        float size=buttonHeight*.48f;
        c.save();c.translate(w*.5f-size*.5f,h*.015f);c.scale(size/100f,size/100f);
        sword(c,-42f-spread,-1f,envelope);
        sword(c,42f+spread,1f,envelope);
        c.restore();
        if(running)postInvalidateOnAnimation();
    }
    private void sword(Canvas c,float rotation,float side,float shine){
        c.save();c.translate(side*shine*5f,0);c.rotate(rotation,50,50);
        p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(5f);
        p.setColor(0xff633b16);c.drawPath(blade,p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(0xffe6f3ff);c.drawPath(blade,p);
        p.setColor(0xff91b9e1);c.drawPath(facet,p);
        p.setColor(0xffe8b44f);c.drawRoundRect(guard,2,2,p);
        p.setColor(0xff75441f);c.drawRoundRect(grip,2,2,p);
        p.setColor(0xffffe2a0);c.drawCircle(50,92,5,p);
        if(shine>0){p.setColor(0xfffff5d6);p.setAlpha((int)(shine*220));p.setStrokeWidth(2);c.drawLine(50,12,50,57,p);p.setAlpha(255);}
        c.restore();
    }
}
