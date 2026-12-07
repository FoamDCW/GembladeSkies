package com.gemblade.skies;
/** Per-patch tessellation budget; only validated lower-density meshes are used. */
final class MeshBudget {
    private static final int[][] SIZES={{32,28},{18,16},{30,22},{11,8},{20,19},{12,8},{8,8}};
    static int columns(int k){return SIZES[k][0];}
    static int rows(int k){return SIZES[k][1];}
    static int triangles(){int n=0;for(int[] s:SIZES)n+=2*s[0]*s[1];return n;}
    static float[] grid(int[] r,int nx,int ny){float[] a=new float[(nx+1)*(ny+1)*2];int i=0;for(int y=0;y<=ny;y++)for(int x=0;x<=nx;x++){a[i++]=x==nx?r[2]:r[0]+(r[2]-r[0])*x/(float)nx;a[i++]=y==ny?r[3]:r[1]+(r[3]-r[1])*y/(float)ny;}return a;}
    private static float interp(float[] a,int nx,int ny,int[] r,float x,float y,int axis,boolean slash){float u=(x-r[0])*nx/(r[2]-r[0]),v=(y-r[1])*ny/(r[3]-r[1]);int col=Math.min(nx-1,(int)u),row=Math.min(ny-1,(int)v);u-=col;v-=row;int i=2*(row*(nx+1)+col)+axis,j=i+2,m=i+2*(nx+1),n=m+2;
        if(slash)return u+v<=1?a[i]+u*(a[j]-a[i])+v*(a[m]-a[i]):a[n]+(1-u)*(a[m]-a[n])+(1-v)*(a[j]-a[n]);
        return u>=v?a[i]+u*(a[j]-a[i])+v*(a[n]-a[j]):a[i]+v*(a[m]-a[i])+u*(a[n]-a[m]);}
    private static float area(float[] a,int i,int j,int k){return (a[j]-a[i])*(a[k+1]-a[i+1])-(a[j+1]-a[i+1])*(a[k]-a[i]);}
    public static void main(String[] args){int old=2*32*28;long samples=0;float worst=0;for(int k=1;k<7;k++){int[] r=CastMotion.PATCHES[k];int ox=CastMotion.columns(r),oy=CastMotion.rows(r),nx=columns(k),ny=rows(k);old+=2*ox*oy;float[] g=grid(r,ox,oy),h=grid(r,nx,ny),a=g.clone(),b=h.clone();PreparedMesh p=new PreparedMesh(k,g),q=new PreparedMesh(k,h);float max=0;float cell=(r[2]-r[0])/(float)nx*(r[3]-r[1])/ny;
        for(int f=0;f<240;f++){float t=f*.137f;p.evaluate(t,a);q.evaluate(t,b);for(int row=0;row<=ny;row++)for(int col=0;col<=nx;col++){int i=2*(row*(nx+1)+col);if(!Float.isFinite(b[i])||!Float.isFinite(b[i+1]))throw new AssertionError("nonfinite");if((row==0||row==ny||col==0||col==nx)&&(b[i]!=h[i]||b[i+1]!=h[i+1]))throw new AssertionError("boundary moved");if(row<ny&&col<nx){int j=i+2,m=i+2*(nx+1),n=m+2;if(area(b,i,j,m)<cell*.12f||area(b,j,n,m)<cell*.12f||area(b,i,j,n)<cell*.12f||area(b,i,n,m)<cell*.12f)throw new AssertionError("folded");}}
            // Dense 1 reference-pixel grid, both possible triangulations; sampled evidence.
            if(ox!=nx||oy!=ny)for(float y=r[1];y<=r[3];y++)for(float x=r[0];x<=r[2];x++)for(int d=0;d<2;d++){float dx=interp(a,ox,oy,r,x,y,0,d==0)-interp(b,nx,ny,r,x,y,0,d==0),dy=interp(a,ox,oy,r,x,y,1,d==0)-interp(b,nx,ny,r,x,y,1,d==0);max=Math.max(max,(float)Math.hypot(dx,dy));samples++;}}
        if(max>.5f)throw new AssertionError("Mesh deviation "+k+": "+max);worst=Math.max(worst,max);System.out.println("mesh "+k+" "+ox+"x"+oy+" -> "+nx+"x"+ny+" max sampled deviation "+max);}
        if(triangles()>=old)throw new AssertionError("No triangle reduction");System.out.println("MESH_BUDGET PASS: "+old+" -> "+triangles()+" triangles; "+samples+" samples; max sampled deviation "+worst+" reference px");}
}
