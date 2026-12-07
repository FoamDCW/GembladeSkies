package com.gemblade.skies;
import android.graphics.*;

/** Independent transparent environmental FX over the user-approved flattened artwork. */
final class TitleAtmosphere {
    private final Bitmap cloud;
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG|Paint.FILTER_BITMAP_FLAG);
    private final RectF dst=new RectF();
    TitleAtmosphere(Bitmap cloud){this.cloud=cloud;}
    private static float phase(float t,float offset){float v=t+offset;return v-(float)Math.floor(v);}
    void draw(Canvas c,float t){
        // Sky mist stays in a clear sky strip above the hero; original clouds remain baked.
        c.save();c.clipRect(95,410,690,462);
        p.setAlpha(110);
        for(int i=0;i<2;i++){
            float z=phase(t*.018f,i*.5f),x=30+z*625;
            dst.set(x,417+i*9,x+190,447+i*9);
            p.setAlpha((int)(100*Math.sin(Math.PI*z)));c.drawBitmap(cloud,null,dst,p);
        }
        c.restore();
        water(c,t,22,60,488,629,0f);
        water(c,t,727,766,512,638,.27f);
        for(int i=0;i<14;i++){
            float z=phase(t*.05f,i/14f);
            float x=(i*113+35+32*(float)Math.sin(t*.6+i))%864,y=410+z*525;
            p.setColor(Color.argb((int)(115*Math.sin(Math.PI*z)),255,155,203));
            c.save();c.rotate(t*20+i*33,x,y);c.drawOval(x-3,y-1.5f,x+3,y+1.5f,p);c.restore();
        }
    }
    private void water(Canvas c,float t,float left,float right,float top,float bottom,float seed){
        c.save();c.clipRect(left,top,right,bottom);
        for(int i=0;i<10;i++){
            float z=phase(t*(.42f+i%3*.06f),i/10f+seed);
            float x=left+3+(i*.618f%1)*(right-left-6),y=top+z*(bottom-top);
            int alpha=(int)(105*Math.sin(Math.PI*z));
            p.setColor(Color.argb(alpha,190,244,255));p.setStrokeWidth(i%3==0?1.8f:1f);
            c.drawLine(x,y,x,y+9+i%3*4,p);
            p.setColor(Color.argb(alpha/3,89,198,255));p.setStrokeWidth(3.2f);c.drawLine(x,y+8,x,y+22,p);
        }
        c.restore();
    }
}
