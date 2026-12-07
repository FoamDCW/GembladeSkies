package com.gemblade.skies;

/** Precomputed spatial coefficients for exactly the existing CastMotion curves. */
final class PreparedMesh {
    private final float[] grid;
    private final float[] frequencies;
    private final float[][] sinWeights,cosWeights;
    private final int kind;
    private final int[] r;
    PreparedMesh(int kind,float[] grid){
        this.kind=kind;this.grid=grid;r=CastMotion.PATCHES[kind];
        frequencies=switch(kind){
            case 0 -> new float[]{1.4f,1.8f,6.2f,2.2f,2.1f};
            case 1 -> new float[]{2.4f};
            case 2 -> new float[]{2.1f};
            case 3 -> new float[]{1.8f};
            case 4 -> new float[]{3.6f};
            case 5 -> new float[]{2.3f};
            case 6 -> new float[]{1.65f};
            default -> throw new IllegalArgumentException("kind");
        };
        sinWeights=new float[frequencies.length][grid.length];
        cosWeights=new float[frequencies.length][grid.length];
        for(int i=0;i<grid.length;i+=2)prepare(i);
    }
    private static float smooth(float x){x=Math.max(0f,Math.min(1f,x));return x*x*(3f-2f*x);}
    private static float window(float x,float a,float b,float c,float d){
        if(x<=a||x>=d)return 0f;
        return x<b?smooth((x-a)/(b-a)):x>c?smooth((d-x)/(d-c)):1f;
    }
    private static float spot(float x,float y,float cx,float cy,float rx,float ry){
        float u=(x-cx)/rx,v=(y-cy)/ry;
        return smooth(1f-u*u-v*v);
    }
    private void add(int k,int i,float amplitude,double phase){
        sinWeights[k][i]+=amplitude*(float)Math.cos(phase);
        cosWeights[k][i]+=amplitude*(float)Math.sin(phase);
    }
    private void prepare(int i){
        float x=grid[i],y=grid[i+1],w;
        switch(kind){
            case 0:
                w=window(x,65,120,278,315)*window(y,465,495,645,665);
                add(0,i,w*.8f,0);add(1,i+1,w*5.2f,0);
                w=spot(x,y,118,557,40,27);add(2,i,w*2.1f,0);add(2,i+1,w*5.6f,0);
                w=spot(x,y,136,593,24,18);add(2,i+1,w*2.8f,.3f);
                w=spot(x,y,291,574,19,15);add(2,i,w*1.6f,.48f);add(2,i+1,w*4.8f,.48f);
                w=spot(x,y,175,485,19,12);add(3,i,w*1.2f,.8f);
                w=spot(x,y,190,611,24,16);add(4,i,w*1.1f,1.1f);break;
            case 1:
                w=spot(x,y,400,451,65,25);add(0,i,w*2.4f,0);add(0,i+1,w*1.4f,.8f);
                w=spot(x,y,346,493,29,43);add(0,i,w*2.5f,y*.035f);add(0,i+1,w,.7f);break;
            case 2:
                w=spot(x,y,145,731,54,45);add(0,i,w*3.1f,y*.026f);add(0,i+1,w*4.5f,x*.024f);
                w=spot(x,y,110,781,24,33);add(0,i,w*2.1f,.9f);add(0,i+1,w*3.1f,1.2f);break;
            case 3:
                w=spot(x,y,423,626,45,35);add(0,i,w*(x-423)*.025f,0);add(0,i+1,w*1.3f,0);break;
            case 4:
                w=spot(x,y,580,654,48,39);add(0,i,w*3.3f,0);add(0,i+1,w*6f,0);
                w=spot(x,y,600,714,40,31);add(0,i,w*2f,.5f);add(0,i+1,w*4.6f,.5f);break;
            case 5:
                w=spot(x,y,609,788,32,22);add(0,i,w*3.6f,.8f);add(0,i+1,w*2.2f,.8f);break;
            case 6:
                w=spot(x,y,723,772,29,27);add(0,i,w*(x-723)*.035f,0);add(0,i+1,w*1.4f,0);break;
        }
        float edge=window(x,r[0],r[0]+8,r[2]-8,r[2])*window(y,r[1],r[1]+8,r[3]-8,r[3]);
        for(int k=0;k<frequencies.length;k++){
            sinWeights[k][i]*=edge;sinWeights[k][i+1]*=edge;
            cosWeights[k][i]*=edge;cosWeights[k][i+1]*=edge;
        }
    }
    void evaluate(float t,float[] out){
        System.arraycopy(grid,0,out,0,grid.length);
        for(int k=0;k<frequencies.length;k++){
            float angle=t*frequencies[k],sn=(float)Math.sin(angle),cs=(float)Math.cos(angle);
            float[] sw=sinWeights[k],cw=cosWeights[k];
            for(int i=0;i<grid.length;i++)out[i]+=sw[i]*sn+cw[i]*cs;
        }
    }
    public static void main(String[] args){
        long checks=0;float maxError=0;
        for(int k=0;k<CastMotion.PATCHES.length;k++){
            int[] r=CastMotion.PATCHES[k];int nx=CastMotion.columns(r),ny=CastMotion.rows(r);
            float[] grid=new float[(nx+1)*(ny+1)*2],actual=new float[grid.length],expected=new float[grid.length];
            int idx=0;
            for(int row=0;row<=ny;row++)for(int col=0;col<=nx;col++){
                grid[idx++]=col==nx?r[2]:r[0]+(r[2]-r[0])*col/(float)nx;
                grid[idx++]=row==ny?r[3]:r[1]+(r[3]-r[1])*row/(float)ny;
            }
            PreparedMesh p=new PreparedMesh(k,grid);
            for(int frame=0;frame<480;frame++){
                float t=frame*.05f;p.evaluate(t,actual);
                for(int i=0;i<grid.length;i+=2)CastMotion.vertex(k,grid[i],grid[i+1],t,expected,i);
                for(int i=0;i<grid.length;i++){
                    float e=Math.abs(actual[i]-expected[i]);maxError=Math.max(e,maxError);
                    if(e>.002f)throw new AssertionError("Curve mismatch "+k+" "+frame+" "+i+" "+e);
                    checks++;
                }
            }
        }
        System.out.println("PREPARED_MESH PASS: "+checks+" coordinates; max difference "+maxError+" reference px");
    }
}
