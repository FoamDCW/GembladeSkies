package com.gemblade.skies;

import android.graphics.*;

/** Independent atmospheric overlays in the shared 864x1536 title coordinates.
 * Same visual vocabulary as TitleAtmosphere, but anchored to this scene's actual waterfalls.
 * No meshes, background copies or per-frame bitmap allocations.
 */
final class GameLoadingAtmosphere {
    private final Bitmap cloud;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final RectF dst=new RectF();
    private static final float[][] STARS={{288,61},{427,22},{503,99},{619,200},{213,351},{649,421},{22,836},{834,931}};
    GameLoadingAtmosphere(Bitmap cloud){this.cloud=cloud;}
    private static float wrap(float v){return v-(float)Math.floor(v);}
    private static float sin(double v){return (float)Math.sin(v);}
    void drawBand(Canvas c,float time,int band){
        final float low=band==0?0:band==1?410:935,high=band==0?410:band==1?935:1536;
        // Match the title waterfall and cloud anchors, then clip to the shared band.
        if(band==0)mist(c,time,125,287,725,405,0f);
        if(band==1){
            mist(c,time,95,410,690,462,.51f);
            water(c,time,22,60,488,629,0f);
            water(c,time,727,766,512,638,.27f);
        }
        p.setShader(null);p.setStyle(Paint.Style.FILL);
        for(int i=0;i<14;i++){
            float phase=wrap(time*.055f+i/14f);
            float x=27+(i*169+41)%808+27*sin(time*.63+i*1.8),y=275+phase*1120;
            if(y<low-12||y>high+12)continue;
            int alpha=(int)(148*sin(Math.PI*phase));
            c.save();c.rotate(time*24+i*31,x,y);
            p.setColor(Color.argb(alpha,255,115,188));
            c.drawOval(x-5,y-2.6f,x+5,y+2.6f,p);
            p.setColor(Color.argb(alpha/2,255,223,245));
            c.drawOval(x-3.6f,y-1.8f,x+.5f,y-.5f,p);c.restore();
        }
        for(int i=0;i<STARS.length;i++){
            float x=STARS[i][0],y=STARS[i][1];
            if(y<low-12||y>high+12)continue;
            float pulse=.5f+.5f*sin(time*2.5+i*1.37);
            float radius=1.1f+2.2f*pulse;
            p.setColor(Color.argb((int)(30+110*pulse),109,216,255));
            c.drawCircle(x,y,radius*1.7f,p);
            p.setColor(Color.argb((int)(110+130*pulse),231,255,255));
            c.drawCircle(x,y,radius*.55f,p);
            p.setStrokeWidth(.8f);c.drawLine(x-radius*1.5f,y,x+radius*1.5f,y,p);
            c.drawLine(x,y-radius*1.8f,x,y+radius*1.8f,p);
        }
        p.setColor(Color.WHITE);p.setAlpha(255);
    }
    private void mist(Canvas c,float t,float l,float top,float r,float bottom,float seed){
        c.save();c.clipRect(l,top,r,bottom);
        p.setColor(Color.WHITE);p.setShader(null);
        for(int i=0;i<2;i++){
            float phase=wrap(t*.022f+seed+i*.5f);
            float x=l-170+phase*(r-l+190),y=top+8+i*20;
            dst.set(x,y,x+225,y+58);
            p.setAlpha((int)(77*sin(Math.PI*phase)));c.drawBitmap(cloud,null,dst,p);
        }
        p.setAlpha(255);c.restore();
    }
    private void water(Canvas c,float t,float l,float r,float top,float bottom,float seed){
        c.save();c.clipRect(l,top,r,bottom);
        p.setShader(null);
        for(int i=0;i<12;i++){
            float phase=wrap(t*(.48f+i%3*.08f)+i/12f+seed);
            float x=l+3+(i*.618f%1)*(r-l-6),y=top+phase*(bottom-top);
            int a=(int)(128*sin(Math.PI*phase));
            p.setColor(Color.argb(a,202,252,255));p.setStrokeWidth(i%3==0?1.7f:1f);
            c.drawLine(x,y,x,y+10+i%3*5,p);
            p.setColor(Color.argb(a/3,66,190,255));p.setStrokeWidth(3.1f);
            c.drawLine(x,y+7,x,y+25,p);
        }
        p.setColor(Color.WHITE);p.setAlpha(255);c.restore();
    }
}
