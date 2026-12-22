# -*- coding: utf-8 -*-
"""
项目A · 第二周 · 熵权法国别风险评分
输入: WGI_5国_2023.csv (第一周生成的干净数据)
输出: 指标权重.csv + 5国风险排名.csv
用法: python 02_entropy.py
"""
import pandas as pd
import numpy as np

# ===== 1. 读取数据 =====
df = pd.read_csv('WGI_5国_2023.csv')
inds = ['VA.PER.RNK', 'PV.PER.RNK', 'GE.PER.RNK',
        'RQ.PER.RNK', 'RL.PER.RNK', 'CC.PER.RNK']
X = df[inds].values.astype(float)

# ===== 2. 正向化 =====
# WGI百分位是"越高越好"(治理越好=风险越低),本身已是正向指标,无需转换
# 如果你的指标里有"越高越差"的(如通胀、外债),才需要反向:
#   X[:, i] = Xmax_i - X[:, i]

# ===== 3. min-max标准化 (消除量纲,压缩到0-1) =====
Xmin, Xmax = X.min(axis=0), X.max(axis=0)
Z = (X - Xmin) / (Xmax - Xmin)

# ===== 4. 计算比重 p_ij =====
P = Z / Z.sum(axis=0)

# ===== 5. 信息熵 e_j 与差异系数 g_j =====
n = X.shape[0]
k = 1 / np.log(n)
e = -k * (P * np.log(P + 1e-12)).sum(axis=0)
g = 1 - e                # 差异系数:越大说明该指标区分度越高

# ===== 6. 权重 w_j =====
w = g / g.sum()

# ===== 7. 综合得分 =====
quality = (Z * w).sum(axis=1) * 100      # 治理质量分(越高越好)
risk = 100 - quality                       # 风险分(越高风险越大)

# ===== 8. 整理输出 =====
res = df[['Country Code', '中文名']].copy()
res['治理质量分'] = quality.round(1)
res['风险分'] = risk.round(1)
res = res.sort_values('风险分', ascending=False).reset_index(drop=True)
res.index = res.index + 1
res.index.name = '排名'

wdf = pd.DataFrame({'指标': inds, '权重(%)': (w * 100).round(1)})

wdf.to_csv('指标权重.csv', encoding='utf-8-sig')
res.to_csv('5国风险排名.csv', encoding='utf-8-sig')

print('=== 各指标权重 ===')
print(wdf.to_string(index=False))
print('\n=== 5国风险排名 ===')
print(res.to_string())
print('\n已保存: 指标权重.csv, 5国风险排名.csv')
