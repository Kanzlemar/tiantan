from geom import mat

# 内檐专用色样集中放在末尾，不改动源镜头使用的材质编号。
def _inner(title, key):
    return mat("井内 · " + title, "ffffff", 0.526, 0.062, key, 0.052, 0.03, 13)


ZG = [_inner("格内团龙 %d" % (i + 1), "zgrid" + str(i)) for i in range(3)]
ZKNOT = _inner("柿蒂纹交点", "zknot")
ZBLUE = _inner("青地对卷金纹", "zring")
ZPOST = _inner("朱地五色云", "zpost")
ZFENG = _inner("双凤枋心", "zfeng")
ZLONG = _inner("双龙枋心", "zlong")
ZBARS = [_inner("弧梁内彩 %d" % (i + 1), "zang" + str(i)) for i in range(2)]
ZRED = mat("井内 · 朱漆横枋", "b14230", 0.554, 0.036, "lacquer", 0.081, 0.016, 14)
ZWOOD = mat("井内 · 暗腔", "46251c", 0.674, 0.028, "wood", 0.116, 0.012, 14)
ZBEAM = mat("井内 · 大青绿", "388c6f", 0.561, 0.044, "lacquer", 0.094, 0.027, 14)
ZBLUEG = mat("井内 · 月青", "85c0a4", 0.54, 0.039, "lacquer", 0.079, 0.039, 14)
ZB = mat("井内 · 石青斗身", "213f80", 0.511, 0.06, "lacquer", 0.077, 0.029, 14)
ZD = mat("井内 · 靛青", "223962", 0.565, 0.03, "lacquer", 0.083, 0.022, 14)
ZDK = mat("井内 · 墨绿", "123f37", 0.596, 0.039, "wood", 0.092, 0.017, 14)
ZJK = mat("井内 · 退晕石绿", "6eb494", 0.568, 0.041, "lacquer", 0.059, 0.031, 14)
ZWHITE = mat("井内 · 沥粉白", "f2e9d9", 0.574, 0.043, "lacquer", 0.041, 0.044, 14)
ZGOLD = mat("井内 · 暗金细边", "d9b76c", 0.425, 0.571, "gilt", 0.041, 0.034, 14)
ZJADE = mat("井内 · 碧青", "4fa386", 0.566, 0.032, "lacquer", 0.094, 0.033, 14)
ZINDIGO = mat("井内 · 框绿", "216045", 0.579, 0.047, "wood", 0.083, 0.022, 14)
