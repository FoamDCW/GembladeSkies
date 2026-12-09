package com.gemblade.skies;

/** Gates redraws on display frame ticks; never queues catch-up frames. */
final class CharacterFrameClock {
    private long last = Long.MIN_VALUE;
    void reset(){last=Long.MIN_VALUE;}
    boolean accept(long frameNanos,int delayMs){
        if(delayMs!=16&&delayMs!=33&&delayMs!=50&&delayMs!=67)throw new IllegalArgumentException("cadence");
        // 1 ms tolerance accommodates 60/90/120 Hz rounding without waiting an extra tick.
        long min=(delayMs-1L)*1000000L;
        if(last!=Long.MIN_VALUE&&frameNanos>=last&&frameNanos-last<min)return false;
        last=frameNanos;return true;
    }
    public static void main(String[] args){
        int cases=0;
        for(int hz:new int[]{60,90,120})for(int delay:new int[]{16,33,50,67}){
            CharacterFrameClock clock=new CharacterFrameClock();long last=-1;int rendered=0;
            long tick=1000000000L/hz;
            for(int i=0;i<hz*10;i++){
                long t=i*tick;
                if(clock.accept(t,delay)){
                    if(last>=0&&(t-last<(delay-1L)*1000000L||t-last>(delay-1L)*1000000L+tick))throw new AssertionError("interval");
                    last=t;rendered++;
                }
            }
            if(rendered<100||rendered>hz*10)throw new AssertionError("count");
            if(!clock.accept(last+500000000L,delay)||clock.accept(last+500000001L,delay))throw new AssertionError("catch up");
            clock.reset();if(!clock.accept(0,delay))throw new AssertionError("reset");
            cases++;
        }
        CharacterFrameClock c=new CharacterFrameClock();if(!c.accept(0,67)||c.accept(20000000,67)||!c.accept(20000000,16))throw new AssertionError("tier change");
        System.out.println("Character frame clock PASS refresh_cadence_cases="+cases+" no_catchup=true reset=true");
    }
}
