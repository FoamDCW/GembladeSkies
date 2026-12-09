package com.gemblade.skies;

/** The scene may animate only while the page is visible and input/FX are idle. */
final class CharacterScenePolicy {
    static boolean animate(boolean motionAllowed,boolean keyboard,boolean saving,boolean disposed){
        return motionAllowed&&!keyboard&&!saving&&!disposed;
    }
    private static boolean at(int state){return animate((state&1)!=0,(state&2)!=0,(state&4)!=0,(state&8)!=0);}
    public static void main(String[] args){
        int transitions=0;
        for(int from=0;from<16;from++)for(int to=0;to<16;to++){
            if(at(from)!=(from==1)||at(to)!=(to==1))throw new AssertionError("scene gate");
            transitions++;
        }
        // Keyboard closes during save: remain paused until save finishes.
        if(at(3)||at(7)||at(5)||!at(1)||at(0)||at(9))throw new AssertionError("lifecycle gate");
        System.out.println("Character scene policy PASS states=16 transitions="+transitions);
    }
}
