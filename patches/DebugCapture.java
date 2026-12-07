package com.gemblade.skies;
import android.content.Context;
import android.os.SystemClock;
import android.util.Log;
import java.io.File;

/** Debug-only bounded handshake with the emulator evidence collector.
 * Runs on the loader worker, never on the UI thread.
 */
final class DebugCapture {
    static long await(Context context,String stage) throws InterruptedException {
        if(!BuildConfig.DEBUG)return 0;
        File signal=new File(context.getFilesDir(),"capture_"+stage+"_done");
        long start=SystemClock.elapsedRealtime();
        while(!signal.isFile()){
            if(SystemClock.elapsedRealtime()-start>=60000)
                throw new IllegalStateException("Debug screenshot acknowledgement timed out: "+stage);
            Thread.sleep(50);
        }
        if(!signal.delete())throw new IllegalStateException("Cannot consume capture signal: "+stage);
        long elapsed=SystemClock.elapsedRealtime()-start;
        Log.i("GembladeCapture","released stage="+stage+" wait_ms="+elapsed);
        return elapsed;
    }
}
