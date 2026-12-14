"""Create the three facade study sheets from the offline viewer only."""
import houhai_comparison as layout

layout.WORK=layout.WORK.parent/'excellence'
layout.OUT=layout.WORK/'next'/'幕墙复核'
layout.OUT.mkdir(exist_ok=True)
layout.sheet('中金与乐信',[('atrium','中金大厦 · 立面与低层平台'),('crown','上部中庭 · 倒三角开口与斜撑'),('lex','乐信大厦 · 折线与遮阳片')])
layout.sheet('卓越与门厅',[('slope','卓越后海金融中心 · 主塔与斜面基座'),('fold','曲面竖肋与侧面收口'),('lobby','乐信大厦 · 三角门厅')])
layout.sheet('幕墙和街坊',[('lenovo','联想后海中心 · 银灰竖框与玻璃'),('block','东南街坊 · 退台、庭院和低层屋顶'),('city','片区玻璃色调 · 日间')])
