package com.gemblade.skies;

import android.content.res.Resources;
import android.graphics.*;
import android.util.SparseArray;
import android.os.SystemClock;

/** Worker-owned until published to the main thread; no Android Views created here. */
final class TitleResources {
    interface Progress {void step(int done,String label);}
    interface Preview {void ready(Bitmap scene,Bitmap logo,Bitmap frame);}
    static final int TOTAL=27;
    private final SparseArray<Bitmap> images=new SparseArray<>();
    final SparseMesh[] sparse=new SparseMesh[7];
    FairyLayer fairy;
    long captureWaitMs;
    private static final int[] SPRITES={R.drawable.title_cast_1_sprite,R.drawable.title_cast_2_sprite,R.drawable.title_cast_3_sprite,R.drawable.title_cast_4_sprite,R.drawable.title_cast_5_sprite,R.drawable.title_cast_6_sprite};
    private static final int[] PLATES={R.drawable.title_cast_1_clean,R.drawable.title_cast_2_clean,R.drawable.title_cast_3_clean,R.drawable.title_cast_4_clean,R.drawable.title_cast_5_clean,R.drawable.title_cast_6_clean};
    private static void check() throws InterruptedException {if(Thread.currentThread().isInterrupted())throw new InterruptedException();}
    Bitmap image(int id){Bitmap b=images.get(id);if(b==null)throw new IllegalStateException("Resource not prepared "+id);return b;}
    static TitleResources load(android.content.Context context,Progress progress,Preview preview,boolean captureLoading) throws InterruptedException {
        Resources res=context.getResources();
        RendererMemo memo=new RendererMemo(context);
        TitleResources out=new TitleResources();
        int[] ids={R.drawable.title_cast_scene,R.drawable.title_logo,R.drawable.title_start_premium,R.drawable.title_cast_native_band,R.drawable.cloud_fx,R.drawable.title_fairy_sprite,
            SPRITES[0],SPRITES[1],SPRITES[2],SPRITES[3],SPRITES[4],SPRITES[5],
            PLATES[0],PLATES[1],PLATES[2],PLATES[4],PLATES[5],R.drawable.title_secondary_premium};
        int done=0;
        for(int id:ids){
            check();
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;
            Bitmap b=BitmapFactory.decodeResource(res,id,o);
            if(b==null)throw new IllegalStateException("Missing resource "+id);
            out.images.put(id,b);progress.step(++done,done==18?"เตรียมภาพและฉากแล้ว":"กำลังเตรียมภาพและฉาก");
            if(done==3)preview.ready(out.image(R.drawable.title_cast_scene),out.image(R.drawable.title_logo),out.image(R.drawable.title_start_premium));
            // Explicit debug screenshot capture only; real 18/27 milestone, no normal-launch wait.
            if(done==18&&captureLoading)out.captureWaitMs=DebugCapture.await(context,"initial");
        }
        check();
        out.fairy=new FairyLayer(out.image(R.drawable.title_fairy_sprite),memo);
        progress.step(++done,"ตรวจสอบการเคลื่อนไหวของนางฟ้า");
        for(int k=1;k<7;k++){
            check();
            int[] box=CastMotion.PATCHES[k];
            int nx=MeshBudget.columns(k),ny=MeshBudget.rows(k);
            float[] grid=MeshBudget.grid(box,nx,ny);
            PreparedMesh prepared=new PreparedMesh(k,grid);
            out.sparse[k]=new SparseMesh(k,out.image(SPRITES[k-1]),nx,ny,grid,prepared::evaluate,memo);
            progress.step(++done,k<=3?"ตรวจสอบการเคลื่อนไหวของฮีโร่":"ตรวจสอบการเคลื่อนไหวของมังกร");
        }
        if(done!=25)throw new IllegalStateException("Unexpected resource count "+done);
        check();
        return out;
    }
}
