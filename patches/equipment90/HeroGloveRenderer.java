package com.gemblade.skies;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/** Provisional cuff compositor; original hand/finger pose is retained.
 * Bare hands and non-Beginner boots are deliberately unsupported. */
public final class HeroGloveRenderer {
    private static final int W=482,H=498;
    private static final EquipmentCatalog.Slot GLOVES=EquipmentCatalog.Slot.GLOVES;
    private static EquipmentCatalog.State base(EquipmentCatalog.State s){
        return s.grant("cloth_gloves").equip(GLOVES,"cloth_gloves");
    }
    public static boolean supports(EquipmentCatalog.State s){
        return s!=null&&s.equipped(GLOVES)!=null&&HeroCapeRenderer.supports(base(s));
    }
    public static Bitmap render(Context c,EquipmentCatalog.State s)throws IOException{
        return render(c,s,0f);
    }
    /** Caller owns returned bitmap; forwards bounded cape pose. */
    public static Bitmap render(Context c,EquipmentCatalog.State s,float swayDegrees)throws IOException{
        if(!Float.isFinite(swayDegrees))throw new IllegalArgumentException("Invalid cape angle");
        if(!supports(s))return null;
        Bitmap body=HeroCapeRenderer.render(c,base(s),swayDegrees);
        String id=s.equipped(GLOVES);
        if("cloth_gloves".equals(id))return body;
        Bitmap gloves=null,result=null;boolean done=false;
        try{
            gloves=load(c,id+".webp");
            result=Bitmap.createBitmap(W,H,Bitmap.Config.ARGB_8888);result.setDensity(Bitmap.DENSITY_NONE);
            Canvas canvas=new Canvas(result);canvas.drawBitmap(body,0,0,null);canvas.drawBitmap(gloves,0,0,null);
            done=true;return result;
        }finally{body.recycle();if(gloves!=null)gloves.recycle();if(!done&&result!=null)result.recycle();}
    }
    private static Bitmap load(Context c,String name)throws IOException{
        try(InputStream in=c.getAssets().open("glove_rig/"+name)){
            BitmapFactory.Options o=new BitmapFactory.Options();o.inScaled=false;o.inPreferredConfig=Bitmap.Config.ARGB_8888;
            Bitmap b=BitmapFactory.decodeStream(in,null,o);
            if(b==null)throw new IOException("Missing "+name);
            if(b.getWidth()!=W||b.getHeight()!=H){b.recycle();throw new IOException("Invalid dimensions "+name);}
            b.setDensity(Bitmap.DENSITY_NONE);return b;
        }
    }
    private static void check(boolean ok,String label){if(!ok)throw new AssertionError(label);}
    private static int[] pixels(Bitmap b){
        int[] p=new int[W*H];b.getPixels(p,0,W,0,0,W,H);return p;
    }
    private static void write(Bitmap b,File f)throws IOException{
        try(FileOutputStream out=new FileOutputStream(f)){check(b.compress(Bitmap.CompressFormat.PNG,100,out),"write "+f);}
    }
    static void runDebugCheck(Context c){
        check(BuildConfig.DEBUG,"debug only");
        EquipmentCatalog.State starter=EquipmentCatalog.beginner();
        File dir=new File(c.getCacheDir(),"glove90_qa");check(dir.isDirectory()||dir.mkdirs(),"QA dir");
        Bitmap mask=null;int tested=0;Set<Integer> fingerprints=new HashSet<>();
        try{
            mask=load(c,"allowed.png");int[] allowed=pixels(mask);
            for(int mix=0;mix<3;mix++){
                EquipmentCatalog.State s=starter;
                if(mix==1)s=s.grant("red_dragon_weapon").equip(EquipmentCatalog.Slot.WEAPON,"red_dragon_weapon")
                    .grant("mithril_headgear").equip(EquipmentCatalog.Slot.HEADGEAR,"mithril_headgear")
                    .grant("iron_armor").equip(EquipmentCatalog.Slot.ARMOR,"iron_armor")
                    .grant("dragon_cape").equip(EquipmentCatalog.Slot.CAPE,"dragon_cape");
                if(mix==2)s=s.unequip(EquipmentCatalog.Slot.WEAPON).unequip(EquipmentCatalog.Slot.CAPE);
                float angle=mix==1?2f:0f;
                Bitmap before=HeroCapeRenderer.render(c,s,angle);
                try{
                    check(before!=null,"missing base");int[] a=pixels(before);
                    for(EquipmentCatalog.SetType set:EquipmentCatalog.SetType.values()){
                        String id=set.id+"_gloves";EquipmentCatalog.State state=s.grant(id).equip(GLOVES,id);
                        String saved=state.encode();Bitmap b=render(c,state,angle);
                        try{
                            check(b!=null&&saved.equals(state.encode()),"invalid state "+id);
                            int[] actual=pixels(b);boolean changed=false;
                            for(int i=0;i<a.length;i++){
                                if((allowed[i]&255)==0)check(a[i]==actual[i],"outside cuff "+id);
                                else if(a[i]!=actual[i])changed=true;
                            }
                            for(int y=277;y<330;y++)for(int x=175;x<250;x++)
                                check(a[y*W+x]==actual[y*W+x],"grip changed "+id);
                            check(changed!=("cloth_gloves".equals(id)),"unexpected glove change "+id);
                            if(set==EquipmentCatalog.SetType.CLOTH)check(b.sameAs(before),"default changed");
                            if(mix==0){check(fingerprints.add(Arrays.hashCode(actual)),"duplicate gloves");write(b,new File(dir,set.id+".png"));}
                            if(mix==1&&set==EquipmentCatalog.SetType.RED_DRAGON)write(b,new File(dir,"red_dragon_mixed.png"));
                            if(mix==2&&set==EquipmentCatalog.SetType.RED_DRAGON)write(b,new File(dir,"red_dragon_unarmed.png"));
                            tested++;
                        }finally{if(b!=null)b.recycle();}
                    }
                }finally{if(before!=null)before.recycle();}
            }
            for(EquipmentCatalog.Slot slot:new EquipmentCatalog.Slot[]{EquipmentCatalog.Slot.ARMOR,GLOVES,EquipmentCatalog.Slot.BOOTS}){
                EquipmentCatalog.State invalid=starter.unequip(slot);check(!supports(invalid)&&render(c,invalid)==null,"unsupported "+slot);
            }
            EquipmentCatalog.State other=starter.grant("iron_boots").equip(EquipmentCatalog.Slot.BOOTS,"iron_boots");
            check(!supports(other)&&render(c,other)==null,"unsupported boots");
            check(tested==21&&fingerprints.size()==7,"coverage");
        }catch(IOException e){throw new AssertionError("glove compositor",e);}
        finally{if(mask!=null)mask.recycle();}
        android.util.Log.i("GembladeGloveQA","PASS glove_variants=7 combinations=21 protected_pixels=true grip_unchanged=true exact_cloth=true unsupported_rejected=true");
    }
}
