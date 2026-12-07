package com.gemblade.skies;

/** Analytic, bounded displacements for the approved flattened title artwork.
 *  No random per-frame changes; all patch borders and protected anchor regions remain fixed.
 */
final class CastMotion {
    // Rectangles match title_cast_scene.webp (864 x 1536). Non-overlapping interiors.
    static final int[][] PATCHES={
        {65,465,315,665},   // fairy: coherent hover plus two independent wing lobes
        {315,415,490,563},  // hero: upper/left hair, face excluded
        {75,665,310,837},   // hero: cape edge, sword excluded
        {350,578,502,676},  // hero: upper torso
        {530,610,684,758},  // dragon: wings, not head
        {565,758,670,817},  // dragon: tail, not feet
        {684,737,765,816}   // dragon: body breathing
    };
    private static float sin(double x){return (float)Math.sin(x);}
    private static float smooth(float x){x=Math.max(0f,Math.min(1f,x));return x*x*(3f-2f*x);}
    private static float window(float x,float a,float b,float c,float d){
        if(x<=a||x>=d)return 0f;
        return x<b?smooth((x-a)/(b-a)):x>c?smooth((d-x)/(d-c)):1f;
    }
    private static float spot(float x,float y,float cx,float cy,float rx,float ry){
        float u=(x-cx)/rx,v=(y-cy)/ry;
        return smooth(1f-u*u-v*v);
    }
    static void vertex(int kind,float x,float y,float t,float[] out,int i){
        float dx=0f,dy=0f,w;
        switch(kind){
            case 0:
                // A flat central plateau translates face/body together, without face shear.
                w=window(x,65,120,278,315)*window(y,465,495,645,665);
                dx=w*.8f*sin(t*1.4f);
                dy=w*5.2f*sin(t*1.8f);
                // Left and right wing tips have separate lobes and phases.
                w=spot(x,y,118,557,40,27);
                dx+=w*2.1f*sin(t*6.2f);
                dy+=w*5.6f*sin(t*6.2f);
                w=spot(x,y,136,593,24,18);
                dy+=w*2.8f*sin(t*6.2f+.3f);
                w=spot(x,y,291,574,19,15);
                dx+=w*1.6f*sin(t*6.2f+.48f);
                dy+=w*4.8f*sin(t*6.2f+.48f);
                w=spot(x,y,175,485,19,12);
                dx+=w*1.2f*sin(t*2.2f+.8f);
                w=spot(x,y,190,611,24,16);
                dx+=w*1.1f*sin(t*2.1f+1.1f);
                break;
            case 1:
                w=spot(x,y,400,451,65,25);
                dx=w*2.4f*sin(t*2.4f);dy=w*1.4f*sin(t*2.4f+.8f);
                w=spot(x,y,346,493,29,43);
                dx+=w*2.5f*sin(t*2.4f+y*.035f);dy+=w*sin(t*2.4f+.7f);
                break;
            case 2:
                w=spot(x,y,145,731,54,45);
                dx=w*3.1f*sin(t*2.1f+y*.026f);dy=w*4.5f*sin(t*2.1f+x*.024f);
                w=spot(x,y,110,781,24,33);
                dx+=w*2.1f*sin(t*2.1f+.9f);dy+=w*3.1f*sin(t*2.1f+1.2f);
                break;
            case 3:
                w=spot(x,y,423,626,45,35);
                dx=w*(x-423)*.025f*sin(t*1.8f);dy=w*1.3f*sin(t*1.8f);
                break;
            case 4:
                w=spot(x,y,580,654,48,39);
                dx=w*3.3f*sin(t*3.6f);dy=w*6.0f*sin(t*3.6f);
                w=spot(x,y,600,714,40,31);
                dx+=w*2.0f*sin(t*3.6f+.5f);dy+=w*4.6f*sin(t*3.6f+.5f);
                break;
            case 5:
                w=spot(x,y,609,788,32,22);
                dx=w*3.6f*sin(t*2.3f+.8f);dy=w*2.2f*sin(t*2.3f+.8f);
                break;
            case 6:
                w=spot(x,y,723,772,29,27);
                dx=w*(x-723)*.035f*sin(t*1.65f);dy=w*1.4f*sin(t*1.65f);
                break;
            default: throw new IllegalArgumentException("Unknown motion patch");
        }
        // Exact fixed boundaries prevent seams, even if a lobe is later enlarged.
        int[] r=PATCHES[kind];
        float edge=window(x,r[0],r[0]+8,r[2]-8,r[2])*window(y,r[1],r[1]+8,r[3]-8,r[3]);
        out[i]=x+dx*edge;out[i+1]=y+dy*edge;
    }
    static int columns(int[] r){return Math.max(8,(r[2]-r[0]+7)/8);}
    static int rows(int[] r){return Math.max(8,(r[3]-r[1]+7)/8);}
    private static void require(boolean ok,String why){if(!ok)throw new AssertionError(why);}
    private static float area(float[] a,int i,int j,int k){
        return (a[j]-a[i])*(a[k+1]-a[i+1])-(a[j+1]-a[i+1])*(a[k]-a[i]);
    }
    // Pure-Java test, independent of the Android SDK. Exercises actual runtime formulas.
    public static void main(String[] args){
        int frames=240,checks=0;
        float[] points=new float[4];
        for(int k=0;k<PATCHES.length;k++){
            int[] r=PATCHES[k];int nx=columns(r),ny=rows(r),stride=(nx+1)*2;
            float[] v=new float[(nx+1)*(ny+1)*2];
            float cellArea=(r[2]-r[0])/(float)nx*(r[3]-r[1])/ny;
            for(int frame=0;frame<frames;frame++){
                float t=frame*.05f;
                for(int row=0;row<=ny;row++)for(int col=0;col<=nx;col++){
                    float x=col==nx?r[2]:r[0]+(r[2]-r[0])*col/(float)nx;
                    float y=row==ny?r[3]:r[1]+(r[3]-r[1])*row/(float)ny;
                    int i=row*stride+col*2;
                    vertex(k,x,y,t,v,i);
                    require(Float.isFinite(v[i])&&Float.isFinite(v[i+1]),"nonfinite");
                    require(Math.abs(v[i]-x)<=12f&&Math.abs(v[i+1]-y)<=12f,"excess displacement");
                    if(row==0||row==ny||col==0||col==nx)require(v[i]==x&&v[i+1]==y,"moving boundary");
                    checks++;
                }
                for(int row=0;row<ny;row++)for(int col=0;col<nx;col++){
                    int i=row*stride+col*2,j=i+2,m=i+stride,n=m+2;
                    require(area(v,i,j,m)>cellArea*.12f&&area(v,j,n,m)>cellArea*.12f,"folded mesh "+k);
                    checks++;
                }
                if(k==0){
                    vertex(k,205,527,t,points,0);vertex(k,238,548,t,points,2);
                    require(Math.abs((points[0]-205)-(points[2]-238))<.001f&&Math.abs((points[1]-527)-(points[3]-548))<.001f,"fairy face shear");
                    checks++;
                }
                if(k==1){
                    vertex(k,427,528,t,points,0);require(points[0]==427&&points[1]==528,"hero face moved");checks++;
                }
            }
        }
        // Patch interiors must not overlap; no later mesh can overwrite another.
        for(int i=0;i<PATCHES.length;i++)for(int j=i+1;j<PATCHES.length;j++){
            int[] a=PATCHES[i],b=PATCHES[j];
            require(a[2]<=b[0]||b[2]<=a[0]||a[3]<=b[1]||b[3]<=a[1],"overlapping patches");checks++;
        }
        System.out.println("CAST_MOTION PASS: "+checks+" vertex/cell/anchor checks over "+frames+" phases per patch");
    }
}
