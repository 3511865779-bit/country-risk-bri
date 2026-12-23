# -*- coding: utf-8 -*-
"""
项目A · 第一周 · 从世界银行官方API下载WGI六维指标并清洗
输入: 世界银行 WGI Percentile Rank 官方CSV(zip) —— 无需手动下载
输出: WGI_5国_2023.csv (与 02_entropy.py 配套)
用法: python 01_fetch_data.py
依赖: 只需 pandas (urllib/zipfile 为 Python 内置，无需额外安装)
特点: 带本地缓存 wgi_cache/，网络超时后重跑会自动跳过已下载的指标
"""
import io
import os
import time
import zipfile
import urllib.request
import pandas as pd

# ===== 1. 配置：6项WGI指标 + 5个一带一路国家 =====
INDS = ['VA.PER.RNK', 'PV.PER.RNK', 'GE.PER.RNK',
        'RQ.PER.RNK', 'RL.PER.RNK', 'CC.PER.RNK']
COUNTRIES = {'IDN': '印尼', 'VNM': '越南', 'SAU': '沙特',
             'HUN': '匈牙利', 'MEX': '墨西哥'}
YEAR = '2023'
CACHE = 'wgi_cache'
os.makedirs(CACHE, exist_ok=True)

BASE = 'https://api.worldbank.org/v2/en/indicator/{ind}?downloadformat=csv'
HEADERS = {'User-Agent': 'Mozilla/5.0'}


def fetch_indicator(ind, retries=4):
    """下载单个指标并缓存；已有缓存则直接读取。返回 [Country Code, ind] 原始值"""
    cache_file = os.path.join(CACHE, f'{ind}.csv')
    if os.path.exists(cache_file):
        print(f'  [缓存] {ind} 已有本地缓存，跳过下载')
        return pd.read_csv(cache_file)

    url = BASE.format(ind=ind)
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as resp:
                z = zipfile.ZipFile(io.BytesIO(resp.read()))
            name = [n for n in z.namelist() if n.startswith('API_') and n.endswith('.csv')][0]
            raw = z.read(name).decode('utf-8-sig', errors='ignore')
            # 动态定位表头行(含 Country Code 与 Country Name)
            skip = 0
            for i, line in enumerate(raw.splitlines()):
                if 'Country Code' in line and 'Country Name' in line:
                    skip = i
                    break
            df = pd.read_csv(io.StringIO(raw), skiprows=skip)
            out = df[['Country Code', YEAR]].rename(columns={YEAR: ind})
            out.to_csv(cache_file, index=False)   # 下好立刻存缓存
            print(f'  [OK] {ind} 下载成功并已缓存')
            return out
        except Exception as e:
            print(f'  [重试 {attempt}/{retries}] {ind}: {str(e)[:70]}')
            if attempt == retries:
                raise
            time.sleep(2)


# ===== 2. 逐个下载并合并 =====
print('=== 从世界银行官方API下载 WGI 六维指标（带断点续传）===')
frames = []
for ind in INDS:
    frames.append(fetch_indicator(ind))

all_ = frames[0]
for f in frames[1:]:
    all_ = all_.merge(f, on='Country Code', how='outer')

# ===== 3. 筛选5国 + 10倍缩放校正 =====
# 世界银行CSV导出的百分位被放大了10倍(如 652.45 -> 真实 65.2)，需 /10 还原到0-100
sub = all_[all_['Country Code'].isin(COUNTRIES)].copy()
for ind in INDS:
    sub[ind] = pd.to_numeric(sub[ind], errors='coerce') / 10
sub = sub.round(1)

# 校验：范围必须落在 0-100
assert sub[INDS].min().min() >= 0 and sub[INDS].max().max() <= 100, '数值超出0-100，请检查缩放校正'

# ===== 4. 整理列顺序并保存 =====
sub.insert(1, '中文名', sub['Country Code'].map(COUNTRIES))
sub = sub[['Country Code', '中文名'] + INDS].sort_values('Country Code')
sub.to_csv('WGI_5国_2023.csv', index=False, encoding='utf-8-sig')

print('\n=== 清洗后 5国 WGI 2023 (百分位 0-100) ===')
print(sub.to_string(index=False))
print('\n已保存: WGI_5国_2023.csv')
