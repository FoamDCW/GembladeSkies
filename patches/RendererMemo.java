package com.gemblade.skies;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.os.Build;
import android.os.PowerManager;
import android.util.Log;

/** Device/install-scoped renderer choices. Stores decisions only, not images or player data. */
final class RendererMemo {
    private static final long TTL=24L*60*60*1000;
    private final SharedPreferences prefs;
    private final String signature;
    RendererMemo(Context context){
        prefs=context.getSharedPreferences("renderer_memo",Context.MODE_PRIVATE);
        long updated=-1;
        try{PackageInfo p=context.getPackageManager().getPackageInfo(context.getPackageName(),0);updated=p.lastUpdateTime;}
        catch(android.content.pm.PackageManager.NameNotFoundException ignored){}
        PowerManager pm=(PowerManager)context.getSystemService(Context.POWER_SERVICE);
        signature="hybrid-v1|"+updated+"|"+Build.FINGERPRINT+"|"+Build.VERSION.SDK_INT+"|"+
            context.getResources().getDisplayMetrics().densityDpi+"|"+(pm!=null&&pm.isPowerSaveMode());
        synchronized(RendererMemo.class){
            if(!signature.equals(prefs.getString("signature","")))
                prefs.edit().clear().putString("signature",signature).commit();
        }
    }
    int get(int kind,int full,int candidate){
        synchronized(RendererMemo.class){
            if(!signature.equals(prefs.getString("signature","")))return -1;
            long age=System.currentTimeMillis()-prefs.getLong("time"+kind,0);
            int choice=prefs.getInt("choice"+kind,-1);
            if(age<0||age>=TTL||choice<0||choice>4||
                prefs.getInt("full"+kind,-1)!=full||prefs.getInt("candidate"+kind,-1)!=candidate)return -1;
            return choice;
        }
    }
    void put(int kind,int full,int candidate,int choice){
        if(Thread.currentThread().isInterrupted())return;
        synchronized(RendererMemo.class){
            if(signature.equals(prefs.getString("signature","")))
                prefs.edit().putInt("choice"+kind,choice).putInt("full"+kind,full).putInt("candidate"+kind,candidate)
                    .putLong("time"+kind,System.currentTimeMillis()).apply();
        }
    }
    void invalidate(int kind){
        synchronized(RendererMemo.class){
            if(signature.equals(prefs.getString("signature","")))
                prefs.edit().remove("choice"+kind).remove("time"+kind).apply();
        }
    }
}
