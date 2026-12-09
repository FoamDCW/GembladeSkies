package com.gemblade.skies;

/** Draw-sampled blink state. Missed ticks do not erase the next blink or queue old blinks. */
final class CharacterBlinkClock {
    static final long PERIOD_MS=4800, FIRST_MS=3500, CLOSED_MS=140;
    private long next=-1, closedSince=-1, last=-1, completed=-1;
    void reset(){next=closedSince=last=completed=-1;}
    private static long nextAfter(long phase){
        long delta=phase-FIRST_MS;
        return delta<0?FIRST_MS:phase+PERIOD_MS-delta%PERIOD_MS;
    }
    boolean sample(boolean active,long phase){
        completed=-1;
        if(!active){reset();return false;}
        if(phase<0)throw new IllegalArgumentException("negative phase");
        if(next<0||phase<last){reset();last=phase;next=nextAfter(phase);return false;}
        last=phase;
        if(closedSince>=0){
            if(phase-closedSince<CLOSED_MS)return true;
            completed=phase-closedSince;closedSince=-1;
            // Skip any obsolete cycles after a stall, and avoid back-to-back blinks.
            next=nextAfter(phase);
            if(next-phase<2400)next+=PERIOD_MS;
            return false;
        }
        if(phase>=next){closedSince=phase;return true;}
        return false;
    }
    long completedDuration(){return completed;}
    private static void check(boolean b,String msg){if(!b)throw new AssertionError(msg);}
    public static void main(String[] args){
        int cases=0,cycles=0;
        for(int step:new int[]{16,33,50,67,125,180,300})for(int offset=0;offset<step;offset+=11){
            CharacterBlinkClock clock=new CharacterBlinkClock();boolean wasClosed=false;long closedAt=-1;int count=0;
            for(long t=offset;t<30000;t+=step){
                boolean closed=clock.sample(true,t);
                if(closed&&!wasClosed)closedAt=t;
                if(!closed&&wasClosed){long d=clock.completedDuration();check(d==t-closedAt&&d>=CLOSED_MS&&d<CLOSED_MS+step,"blink duration");count++;}
                wasClosed=closed;
            }
            check(count==6,"lost blink at step="+step+" offset="+offset);cycles+=count;cases++;
        }
        CharacterBlinkClock c=new CharacterBlinkClock();
        check(!c.sample(true,0)&&c.sample(true,3700)&&c.sample(true,3700),"crossed window");
        check(!c.sample(true,3840)&&c.completedDuration()==140,"reopen");
        check(c.sample(true,8400)&&!c.sample(false,8410)&&c.completedDuration()==-1,"pause cancels");
        check(!c.sample(true,8410)&&!c.sample(true,8450),"resume open");
        check(c.sample(true,13100)&&!c.sample(true,25000)&&c.completedDuration()==11900,"stall reopens without catchup");
        check(!c.sample(true,25001)&&!c.sample(true,10),"no replay or backwards time");
        System.out.println("Character blink clock PASS sampled_cases="+cases+" complete_cycles="+cycles+" pause=true no_catchup=true");
    }
}
