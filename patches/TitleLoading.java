package com.gemblade.skies;

import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;

/** Separate loading screen; no changes to the approved title layout. */
final class TitleLoading extends FrameLayout {
    private final TextView status,percent;
    private final ProgressBar progress;
    private final Button retry;
    TitleLoading(Context c){
        super(c);
        setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,new int[]{0xff081b42,0xff17467e,0xff081b42}));
        LinearLayout box=new LinearLayout(c);box.setOrientation(LinearLayout.VERTICAL);box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setPadding(dp(24),dp(24),dp(24),dp(24));
        GradientDrawable panel=new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,new int[]{0xff173f77,0xff0a224c});
        panel.setCornerRadius(dp(18));panel.setStroke(dp(2),0xffe8be65);box.setBackground(panel);
        LayoutParams lp=new LayoutParams(-1,-2,Gravity.CENTER);lp.setMargins(dp(24),dp(24),dp(24),dp(24));addView(box,lp);
        TextView title=text("Gemblade Skies",27,0xffffda83,true);box.addView(title,new LinearLayout.LayoutParams(-1,-2));
        TextView subtitle=text("กำลังโหลดทรัพยากร",18,0xffe8f3ff,true);box.addView(subtitle,new LinearLayout.LayoutParams(-1,dp(52)));
        status=text("กำลังเริ่มต้น",14,0xffe8f3ff,false);box.addView(status,new LinearLayout.LayoutParams(-1,dp(48)));
        progress=new ProgressBar(c,null,android.R.attr.progressBarStyleHorizontal);progress.setMax(TitleResources.TOTAL);
        progress.setProgressTintList(ColorStateList.valueOf(0xfff5c760));progress.setProgressBackgroundTintList(ColorStateList.valueOf(0xff0a1632));
        progress.setContentDescription("ความคืบหน้าการโหลดทรัพยากร");box.addView(progress,new LinearLayout.LayoutParams(-1,dp(14)));
        percent=text("0%",20,0xffffda83,true);box.addView(percent,new LinearLayout.LayoutParams(-1,dp(42)));
        retry=new Button(c);retry.setText("ลองใหม่");retry.setAllCaps(false);retry.setVisibility(GONE);box.addView(retry,new LinearLayout.LayoutParams(-1,dp(52)));
    }
    private int dp(int v){return Math.round(v*getResources().getDisplayMetrics().density);}
    private TextView text(String s,int size,int color,boolean bold){TextView v=new TextView(getContext());v.setText(s);v.setTextColor(color);v.setTextSize(size);v.setGravity(Gravity.CENTER);v.setTypeface(Typeface.DEFAULT,bold?Typeface.BOLD:Typeface.NORMAL);return v;}
    void update(int done,String label){status.setText(label);progress.setProgress(done);percent.setText((done*100/TitleResources.TOTAL)+"%");}
    void fail(Runnable again){status.setText("โหลดทรัพยากรไม่สำเร็จ กรุณาลองใหม่");retry.setVisibility(VISIBLE);retry.setOnClickListener(v->again.run());}
}
