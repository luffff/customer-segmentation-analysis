# Power BI 仪表盘设计文档

## 数据模型

5 张表通过 `customer_segment` 字段关联：

```
01_customer_master (客户明细)
   |—— customer_segment → 02_segment_summary (分段汇总)
   |—— customer_segment → 03_churn_risk (流失风险)
   |—— customer_segment → 04_budget_allocation (预算分配)
   |—— customer_segment → 05_coupon_roi (优惠券ROI)
```

## 如何使用

1. 打开 Power BI Desktop
2. 点击"获取数据" → "CSV"
3. 选中 powerbi/ 文件夹下的 5 个 CSV 文件导入
4. 在模型视图建立 `customer_segment` 字段关系

## 推荐仪表盘布局

### 页面 1：客户总览
- KPI 卡片：总客户数、平均月消费、总年消费额
- 柱状图：各客户段客户数分布
- 饼图：年消费额占比
- 表格：各段关键指标对比

### 页面 2：预算与 ROI
- 条形图：各段 ROI 指数排名
- 瀑布图：100 万预算分配方案
- 卡片：推荐预算分配金额
- 表格：优惠券 ROI 模拟数据

### 页面 3：流失与挽留
- 堆叠柱状图：各段流失风险分布
- KPI：高流失风险总人数
- 矩阵：客户段 × 流失风险 × 人数

## DAX 度量值

### 基础指标
```
总客户数 = COUNTROWS('01_customer_master')
平均月消费 = AVERAGE('01_customer_master'[avg_monthly_spend])
平均年消费 = [平均月消费] * 12
高价值客户占比 = CALCULATE([总客户数], '02_segment_summary'[customer_segment] = "High_Value") / [总客户数]
```

### 业务指标
```
总年消费额_万 = SUM('02_segment_summary'[总年消费_万])
高流失风险人数 = CALCULATE(SUM('03_churn_risk'[人数]), '03_churn_risk'[churn_level] IN {"中高风险", "高风险"})
挽留优先级 = RANKX(ALL('02_segment_summary'[customer_segment]), [高流失风险人数], , DESC)
ROI指数 = AVERAGE('04_budget_allocation'[ROI指数])
推荐预算 = SUM('04_budget_allocation'[预算分配])
优惠券ROI = AVERAGE('05_coupon_roi'[ROI])
```

### 动态标题
```
仪表盘标题 = "电商客户价值分析 | " & FORMAT(TODAY(), "yyyy/mm")
```

## 配色方案

| 客户段 | 颜色 |
|--------|------|
| 高价值型 | #e67e22 (橙色) |
| 忠诚型 | #2ecc71 (绿色) |
| 常规型 | #3498db (蓝色) |
| 偶尔型 | #95a5a6 (灰色) |

## 切片器

- 客户段下拉选择
- 流失风险等级切片
- 支付方式筛选
- 地域筛选
