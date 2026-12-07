package com.gemblade.skies;
import android.content.*;
import android.content.res.AssetFileDescriptor;
import android.media.*;
import android.os.*;
import android.util.Log;

/** Offline soundtrack, independently controlled SFX, focus and lifecycle. */
final class TitleAudio {
    private final AudioManager manager;
    private final AudioFocusRequest focus;
    private final Handler handler=new Handler(Looper.getMainLooper());
    private MediaPlayer music;
    private SoundPool pool;
    private int tap,crystal;
    private boolean tapReady,crystalReady,active,focused,released;
    private boolean musicEnabled=true,soundEnabled=true;
    private float bgm=.55f,sfx=.65f,duck=1f;
    TitleAudio(Context c){
        manager=(AudioManager)c.getSystemService(Context.AUDIO_SERVICE);
        AudioAttributes attrs=new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build();
        focus=new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN).setAudioAttributes(attrs).setOnAudioFocusChangeListener(this::onFocus,handler).build();
        try{
            music=new MediaPlayer();
            music.setAudioAttributes(attrs);
            try(AssetFileDescriptor fd=c.getAssets().openFd("title_bgm.wav")){
                music.setDataSource(fd.getFileDescriptor(),fd.getStartOffset(),fd.getLength());
            }
            music.setLooping(true);music.prepare();
            Log.i("GembladeAudio","BGM prepared");
        }catch(Exception e){Log.e("GembladeAudio","BGM preparation failed",e);if(music!=null)music.release();music=null;}
        pool=new SoundPool.Builder().setMaxStreams(3).setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()).build();
        pool.setOnLoadCompleteListener((p,id,status)->{if(released)return;if(id==tap)tapReady=status==0;if(id==crystal)crystalReady=status==0;Log.i("GembladeAudio","SFX load "+id+" status="+status);});
        try(AssetFileDescriptor fd=c.getAssets().openFd("tap.wav")){tap=pool.load(fd,1);}catch(Exception e){Log.e("GembladeAudio","Tap load failed",e);}
        try(AssetFileDescriptor fd=c.getAssets().openFd("crystal.wav")){crystal=pool.load(fd,1);}catch(Exception e){Log.e("GembladeAudio","Crystal load failed",e);}
    }
    void apply(boolean musicOn,boolean soundOn,int musicVolume,int soundVolume){
        musicEnabled=musicOn;soundEnabled=soundOn;bgm=Math.max(0,Math.min(100,musicVolume))/100f;sfx=Math.max(0,Math.min(100,soundVolume))/100f;
        sync();
    }
    void resume(){if(released)return;active=true;focused=manager.requestAudioFocus(focus)==AudioManager.AUDIOFOCUS_REQUEST_GRANTED;duck=1f;sync();}
    void pause(){active=false;focused=false;sync();if(pool!=null)pool.autoPause();manager.abandonAudioFocusRequest(focus);}
    private void onFocus(int change){
        if(released||!active)return;
        if(change==AudioManager.AUDIOFOCUS_GAIN){focused=true;duck=1f;}
        else if(change==AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK){duck=.22f;}
        else {focused=false;duck=1f;}
        sync();if(!focused&&pool!=null)pool.autoPause();
    }
    private void sync(){
        if(released||music==null)return;
        try{music.setVolume(bgm*duck,bgm*duck);boolean run=active&&focused&&musicEnabled&&bgm>0;
            if(run&&!music.isPlaying()){music.start();Log.i("GembladeAudio","BGM started");}
            else if(!run&&music.isPlaying()){music.pause();Log.i("GembladeAudio","BGM paused");}
        }catch(IllegalStateException e){Log.e("GembladeAudio","BGM state",e);}
    }
    void play(boolean special){
        if(released||!active||!focused||!soundEnabled||sfx<=0||pool==null)return;
        int id=special?crystal:tap;boolean ready=special?crystalReady:tapReady;
        if(ready){int stream=pool.play(id,sfx*duck,sfx*duck,1,0,1);Log.i("GembladeAudio","SFX "+(special?"crystal":"tap")+" stream="+stream);}
    }
    void release(){if(released)return;pause();released=true;if(music!=null){music.release();music=null;}if(pool!=null){pool.release();pool=null;}}
}
