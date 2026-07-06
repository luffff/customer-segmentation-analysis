# -*- coding: utf-8 -*-
"""电商客户价值分层分析 - 完整分析流水线"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
import os
warnings.filterwarnings('ignore')
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
sns.set_style('whitegrid')

SRC = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.abspath(os.path.join(SRC, '..'))
DATA_PATH = os.path.join(PRJ, '..', 'retail_customer_segmentation.csv')
FIGS = os.path.join(PRJ, 'figures')
OUT = os.path.join(PRJ, 'output')
os.makedirs(FIGS, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

SEG = ['Occasional', 'Regular', 'Loyal', 'High_Value']
SEG_CN = {'Occasional': '偶尔型', 'Regular': '常规型', 'Loyal': '忠诚型', 'High_Value': '高价值型'}
SEG_C = {'Occasional': '#95a5a6', 'Regular': '#3498db', 'Loyal': '#2ecc71', 'High_Value': '#e67e22'}

# ====== 1. Load & Explore ======
print('[1/5] 数据加载与初步探索')
df = pd.read_csv(DATA_PATH)
print(f'  数据维度: {df.shape[0]} 行 x {df.shape[1]} 列')

md = pd.DataFrame({'缺失数': df.isnull().sum(), '缺失率%': (df.isnull().sum() / len(df) * 100).round(2)})
md = md[md['缺失数'] > 0].sort_values('缺失数', ascending=False)
print('  缺失值分布:')
print(md.to_string())

sc = df['customer_segment'].value_counts()
print('  目标变量分布:')
for s in SEG:
    print(f'    {SEG_CN[s]} ({s}): {sc.get(s,0):>6} ({sc.get(s,0)/len(df)*100:.1f}%)')

# ====== 2. EDA ======
print('[2/5] 探索性数据分析')
FEAT = ['age', 'annual_income', 'months_active', 'avg_monthly_spend',
        'purchase_frequency', 'avg_order_value', 'discount_usage_rate',
        'return_rate', 'browsing_time_minutes', 'support_interactions']
CAT = ['payment_method', 'region']

# 2a KDE
fig, axes = plt.subplots(5, 2, figsize=(16, 22))
for i, col in enumerate(FEAT):
    ax = axes.flatten()[i]
    for s in SEG:
        d = df[df['customer_segment'] == s][col].dropna()
        sns.kdeplot(d, ax=ax, label=SEG_CN[s], color=SEG_C[s], linewidth=1.5)
    ax.set_title(col.replace('_', ' ').title())
    ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig(os.path.join(FIGS, 'eda_kde.png'), dpi=150, bbox_inches='tight')
plt.close()
print('  KDE图 saved')

# 2b Boxplot
fig, axes = plt.subplots(5, 2, figsize=(18, 24))
for i, col in enumerate(FEAT):
    ax = axes.flatten()[i]
    dl = [df[df['customer_segment'] == s][col].dropna() for s in SEG]
    bp = ax.boxplot(dl, labels=[SEG_CN[s] for s in SEG], patch_artist=True,
                    medianprops={'color': 'black', 'linewidth': 2})
    for p, s in zip(bp['boxes'], SEG):
        p.set_facecolor(SEG_C[s]); p.set_alpha(0.7)
    ax.set_title(col.replace('_', ' ').title())
plt.tight_layout()
plt.savefig(os.path.join(FIGS, 'eda_boxplot.png'), dpi=150, bbox_inches='tight')
plt.close()
print('  Boxplot saved')

# 2c Radar
sp = df.groupby('customer_segment')[FEAT].median()
sn = (sp - sp.min()) / (sp.max() - sp.min() + 1e-8)
ang = np.linspace(0, 2 * np.pi, len(FEAT), endpoint=False).tolist()
ang += ang[:1]
fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(polar=True))
for s in SEG:
    v = sn.loc[s].values.flatten().tolist() + [sn.loc[s].values[0]]
    ax.plot(ang, v, 'o-', lw=2, label=SEG_CN[s], color=SEG_C[s])
    ax.fill(ang, v, alpha=0.1, color=SEG_C[s])
ax.set_xticks(ang[:-1])
ax.set_xticklabels([c.replace('_', '\n').title() for c in FEAT], fontsize=9)
ax.set_title('客户段特征轮廓', size=16, pad=25)
ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
plt.tight_layout()
plt.savefig(os.path.join(FIGS, 'eda_radar.png'), dpi=150, bbox_inches='tight')
plt.close()
print('  Radar saved')

# 2d Heatmap
cd = df[FEAT + ['customer_segment']].copy()
cd['seg_code'] = cd['customer_segment'].map({s: i for i, s in enumerate(SEG)})
cm = cd[FEAT + ['seg_code']].corr()
fig, ax = plt.subplots(figsize=(14, 11))
mask = np.triu(np.ones_like(cm, dtype=bool))
sns.heatmap(cm, mask=mask, annot=True, fmt='.2f', cmap='RdBu_r', center=0,
            square=True, linewidths=0.5, ax=ax, annot_kws={'fontsize': 8})
ax.set_title('特征相关性', fontsize=14)
plt.tight_layout()
plt.savefig(os.path.join(FIGS, 'eda_corr.png'), dpi=150, bbox_inches='tight')
plt.close()
print('  Corr heatmap saved')

# 2e Categorical
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
for i, c in enumerate(CAT):
    ct = pd.crosstab(df[c], df['customer_segment'], normalize='index').reindex(columns=SEG)
    ct.plot(kind='bar', stacked=True, ax=axes[i], color=[SEG_C[s] for s in SEG])
    axes[i].set_title(f'{c} vs 客户段')
    axes[i].tick_params(axis='x', rotation=0)
plt.tight_layout()
plt.savefig(os.path.join(FIGS, 'eda_cat.png'), dpi=150, bbox_inches='tight')
plt.close()
print('  Categorical saved')

# 2f Segment distribution
fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar([SEG_CN[s] for s in SEG], [sc.get(s, 0) for s in SEG],
              color=[SEG_C[s] for s in SEG], alpha=0.8)
for b, s in zip(bars, SEG):
    ax.text(b.get_x()+b.get_width()/2, b.get_height()+300,
            f'{sc.get(s,0)}\n({sc.get(s,0)/len(df)*100:.1f}%)', ha='center', fontsize=11)
ax.set_title('客户段分布')
plt.tight_layout()
plt.savefig(os.path.join(FIGS, 'eda_dist.png'), dpi=150, bbox_inches='tight')
plt.close()
print('  Dist saved')

# ====== 3. Feature Engineering ======
print('[3/5] 特征工程')
dt = df.copy()

# 3a Missing
sk = ['annual_income', 'avg_monthly_spend', 'avg_order_value']
nm = ['purchase_frequency', 'discount_usage_rate', 'return_rate',
      'browsing_time_minutes', 'support_interactions']
for c in sk:
    dt[c + '_miss'] = dt[c].isnull().astype(int)
    dt[c] = dt[c].fillna(dt[c].median())
for c in nm:
    dt[c + '_miss'] = dt[c].isnull().astype(int)
    dt[c] = dt[c].fillna(dt[c].mean())
print(f'  缺失处理 + {len(sk)+len(nm)} 缺失标志')

# 3b New features
dt['spend_per_mth'] = dt['avg_monthly_spend'] / (dt['months_active'] + 1)
dt['income_ratio'] = dt['avg_monthly_spend'] / (dt['annual_income'] / 12 + 1)
dt['browse_eff'] = dt['purchase_frequency'] / (dt['browsing_time_minutes'] / 60 + 0.01)
dt['support_rt'] = dt['support_interactions'] / (dt['months_active'] + 1)
dt['discount_sense'] = dt['discount_usage_rate'] * dt['purchase_frequency']
dt['engage_score'] = (dt['purchase_frequency'] * 2 + dt['avg_monthly_spend'] / 100
                      - dt['return_rate'] * 3 + dt['months_active'] / 12)
print('  6衍生特征')

# 3c One-hot
dt = pd.get_dummies(dt, columns=['payment_method', 'region'], drop_first=False)
dt['age_group'] = pd.cut(dt['age'], bins=[0,25,35,45,55,100], labels=['18-25','26-35','36-45','46-55','55+'])
dt = pd.get_dummies(dt, columns=['age_group'], prefix='age')
print('  类别编码完成')

# 3d Binning
for c in ['annual_income', 'avg_monthly_spend', 'browsing_time_minutes']:
    dt[c + '_bin'] = pd.qcut(dt[c].rank(method='first'), q=5, labels=False)
print('  3分箱特征')

# Prepare
feat_cols = [c for c in dt.columns if c not in ['customer_segment', 'customer_id', 'age']]
X = dt[feat_cols].astype(float)
y = dt['customer_segment'].map({s: i for i, s in enumerate(SEG)})
print(f'  X: {X.shape}, Features: {len(feat_cols)}')

# ====== 4. Models ======
print('[4/5] 模型训练与对比')
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, accuracy_score, balanced_accuracy_score
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
scaler = StandardScaler()
X_tr_s = scaler.fit_transform(X_tr)
X_te_s = scaler.transform(X_te)

models = {
    'Logistic': LogisticRegression(max_iter=2000, multi_class='multinomial',
                                   class_weight='balanced', random_state=42, n_jobs=1),
    'XGBoost': XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.08,
                             subsample=0.8, colsample_bytree=0.8, random_state=42, n_jobs=1),
    'LightGBM': LGBMClassifier(n_estimators=300, max_depth=6, learning_rate=0.08,
                               subsample=0.8, colsample_bytree=0.8, num_leaves=31,
                               class_weight='balanced', random_state=42, n_jobs=1, verbose=-1)
}

res = {}
for name, model in models.items():
    print(f'\n  --- {name} ---')
    if name == 'Logistic':
        model.fit(X_tr_s, y_tr); X_u = X_te_s
    else:
        model.fit(X_tr, y_tr); X_u = X_te

    yp = model.predict(X_u)
    res[name] = {k: round(v, 4) for k, v in {
        'Accuracy': accuracy_score(y_te, yp),
        'Bal Acc': balanced_accuracy_score(y_te, yp),
        'Macro F1': f1_score(y_te, yp, average='macro'),
        'Weighted F1': f1_score(y_te, yp, average='weighted')
    }.items()}
    for k, v in res[name].items():
        print(f'    {k}: {v}')

    print('\n    Per-class:')
    rep = classification_report(y_te, yp, target_names=[SEG_CN[s] for s in SEG], output_dict=True)
    for sn in [SEG_CN[s] for s in SEG]:
        r = rep[sn]
        print(f'      {sn}: precision={r["precision"]:.3f} recall={r["recall"]:.3f} f1={r["f1-score"]:.3f}')

    # CM
    cm = confusion_matrix(y_te, yp)
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax,
                xticklabels=[SEG_CN[s] for s in SEG], yticklabels=[SEG_CN[s] for s in SEG])
    ax.set_title(f'{name} - 混淆矩阵')
    plt.tight_layout()
    plt.savefig(os.path.join(FIGS, f'cm_{name.lower().replace(" ", "_")}.png'), dpi=150, bbox_inches='tight')
    plt.close()

    # FI
    if name in ['XGBoost', 'LightGBM']:
        imp = pd.DataFrame({'feature': feat_cols, 'importance': model.feature_importances_})
        imp = imp.sort_values('importance', ascending=False).head(20)
        imp.to_csv(os.path.join(OUT, f'fi_{name.lower()}.csv'), index=False)
        fig, ax = plt.subplots(figsize=(10, 7))
        clrs = plt.cm.Blues(np.linspace(0.4, 0.9, 20))[::-1]
        ax.barh(range(len(imp)), imp['importance'].values, color=clrs)
        ax.set_yticks(range(len(imp))); ax.set_yticklabels(imp['feature'].values)
        ax.invert_yaxis(); ax.set_title(f'{name} - Top20 特征重要性')
        plt.tight_layout()
        plt.savefig(os.path.join(FIGS, f'fi_{name.lower()}.png'), dpi=150, bbox_inches='tight')
        plt.close()
        print('  FI saved')

# ====== 5. Summary ======
print('[5/5] 结果汇总')
r_df = pd.DataFrame(res).T
print('\n对比:')
print(r_df.to_string())
r_df.to_csv(os.path.join(OUT, 'model_comparison.csv'))
best = max(res, key=lambda n: res[n]['Macro F1'])
print(f'\n最佳: {best} (Macro F1={res[best]["Macro F1"]})')

# Summary insights
print('\n' + '='*60)
print('业务建议:')
print('  高价值: 低折扣敏感+低退货 → VIP客服+新品体验')
print('  忠诚:   高活跃+高频率 → 推荐返利+社群运营')
print('  常规:   中等指标 → 会员积分+定向优惠')
print('  偶尔:   低活跃+折扣敏感 → 限时券+新手引导')
print('='*60)
