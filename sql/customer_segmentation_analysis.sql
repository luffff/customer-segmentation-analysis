-- ===========================================================
-- 电商客户价值分层分析 - SQL 脚本
-- 适用环境：SQL Server / PostgreSQL / MySQL
-- 说明：模拟数据库环境下的客户分析流程
-- ===========================================================

-- ===========================================================
-- 1. 数据探索
-- ===========================================================

-- 1.1 数据概览
SELECT COUNT(*) AS 总客户数
      ,COUNT(DISTINCT customer_id) AS 唯一客户数
FROM customer_data;

-- 1.2 缺失值检查
SELECT 'annual_income' AS 字段, COUNT(*) AS 总记录, SUM(CASE WHEN annual_income IS NULL THEN 1 ELSE 0 END) AS 缺失数
FROM customer_data
UNION ALL
SELECT 'avg_monthly_spend' AS 字段, COUNT(*), SUM(CASE WHEN avg_monthly_spend IS NULL THEN 1 ELSE 0 END)
FROM customer_data
UNION ALL
SELECT 'purchase_frequency' AS 字段, COUNT(*), SUM(CASE WHEN purchase_frequency IS NULL THEN 1 ELSE 0 END)
FROM customer_data
UNION ALL
SELECT 'browsing_time_minutes' AS 字段, COUNT(*), SUM(CASE WHEN browsing_time_minutes IS NULL THEN 1 ELSE 0 END)
FROM customer_data;

-- 1.3 目标变量分布
SELECT customer_segment
      ,COUNT(*) AS 客户数
      ,ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 1) AS 占比
FROM customer_data
GROUP BY customer_segment
ORDER BY 客户数 DESC;

-- ===========================================================
-- 2. 客户画像分析
-- ===========================================================

-- 2.1 各客户段关键指标
SELECT customer_segment
      ,COUNT(*) AS 客户数
      ,ROUND(AVG(age), 0) AS 平均年龄
      ,ROUND(AVG(annual_income), 0) AS 平均年收入
      ,ROUND(AVG(months_active), 0) AS 平均活跃月数
      ,ROUND(AVG(avg_monthly_spend), 2) AS 月均消费
      ,ROUND(AVG(purchase_frequency), 2) AS 月均购买次数
      ,ROUND(AVG(avg_order_value), 2) AS 平均客单价
      ,ROUND(AVG(discount_usage_rate), 2) AS 折扣使用率
      ,ROUND(AVG(return_rate), 2) AS 退货率
FROM customer_data
GROUP BY customer_segment
ORDER BY 月均消费 DESC;

-- 2.2 支付方式偏好
SELECT customer_segment
      ,payment_method
      ,COUNT(*) AS 人数
      ,ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(PARTITION BY customer_segment), 1) AS 占比
FROM customer_data
GROUP BY customer_segment, payment_method
ORDER BY customer_segment, 人数 DESC;

-- 2.3 地域分布
SELECT region
      ,ROUND(AVG(avg_monthly_spend), 2) AS 平均月消费
      ,ROUND(AVG(purchase_frequency), 2) AS 平均购买频率
      ,ROUND(AVG(discount_usage_rate), 2) AS 平均折扣使用率
FROM customer_data
GROUP BY region
ORDER BY 平均月消费 DESC;

-- ===========================================================
-- 3. RFM 分析
-- ===========================================================

-- 3.1 RFM 打分（用现有字段模拟）
WITH rfm_raw AS (
    SELECT customer_id, customer_segment
          ,NTILE(5) OVER(ORDER BY months_active DESC) AS R_分 -- 近度（活跃月数）
          ,NTILE(5) OVER(ORDER BY purchase_frequency DESC) AS F_分 -- 频率
          ,NTILE(5) OVER(ORDER BY avg_monthly_spend DESC) AS M_分 -- 金额
    FROM customer_data
)
SELECT rfm_raw.*
      ,(R_分 + F_分 + M_分) AS RFM_总分
      ,CASE
           WHEN (R_分 + F_分 + M_分) >= 13 THEN '高价值客户'
           WHEN (R_分 + F_分 + M_分) >= 9 THEN '潜力客户'
           WHEN (R_分 + F_分 + M_分) >= 5 THEN '一般客户'
           ELSE '低价值客户'
       END AS RFM_分层
INTO rfm_results
FROM rfm_raw;

-- 3.2 RFM 分层对比
SELECT customer_segment
      ,ROUND(AVG(RFM_总分), 1) AS 平均RFM分
FROM rfm_results
GROUP BY customer_segment
ORDER BY 平均RFM分 DESC;

-- ===========================================================
-- 4. 客户价值与 ROI
-- ===========================================================

-- 4.1 预估年度价值
SELECT customer_segment
      ,COUNT(*) AS 客户数
      ,ROUND(AVG(avg_monthly_spend * 12), 0) AS 平均年消费
      ,ROUND(SUM(avg_monthly_spend * 12), 0) AS 总年消费
      ,ROUND(AVG(avg_monthly_spend * 12) / NULLIF(AVG(discount_usage_rate * 50 + return_rate * 30), 0), 1) AS ROI_指数
FROM customer_data
GROUP BY customer_segment
ORDER BY ROI_指数 DESC;

-- 4.2 100万预算分配（按ROI权重）
WITH roi_data AS (
    SELECT customer_segment
          ,COUNT(*) AS 客户数
          ,ROUND(AVG(avg_monthly_spend * 12), 0) AS 平均年消费
          ,ROUND(AVG(avg_monthly_spend * 12) / NULLIF(AVG(discount_usage_rate * 50 + return_rate * 30), 0), 1) AS ROI_指数
    FROM customer_data
    GROUP BY customer_segment
)
SELECT customer_segment
      ,客户数
      ,ROI_指数
      ,ROUND(1000000 * ROI_指数 / SUM(ROI_指数) OVER(), 0) AS 预算分配
      ,ROUND(1000000 * ROI_指数 / SUM(ROI_指数) OVER() / 客户数, 1) AS 人均预算
FROM roi_data
ORDER BY 预算分配 DESC;

-- ===========================================================
-- 5. 流失风险分析
-- ===========================================================

-- 5.1 流失风险评分
SELECT customer_id, customer_segment
      ,ROUND(
           (1.0 - months_active / 72.0) * 0.3
         + (1.0 - browsing_time_minutes / 400.0) * 0.2
         + return_rate * 0.3
         + (1.0 - purchase_frequency / 60.0) * 0.2
       , 2) AS churn_score
      ,CASE
           WHEN (1.0 - months_active / 72.0) * 0.3
              + (1.0 - browsing_time_minutes / 400.0) * 0.2
              + return_rate * 0.3
              + (1.0 - purchase_frequency / 60.0) * 0.2 < 0.3 THEN '低风险'
           WHEN (1.0 - months_active / 72.0) * 0.3
              + (1.0 - browsing_time_minutes / 400.0) * 0.2
              + return_rate * 0.3
              + (1.0 - purchase_frequency / 60.0) * 0.2 < 0.5 THEN '中低风险'
           WHEN (1.0 - months_active / 72.0) * 0.3
              + (1.0 - browsing_time_minutes / 400.0) * 0.2
              + return_rate * 0.3
              + (1.0 - purchase_frequency / 60.0) * 0.2 < 0.7 THEN '中高风险'
           ELSE '高风险'
       END AS churn_level
INTO churn_analysis
FROM customer_data;

-- 5.2 各段高流失风险统计
SELECT customer_segment, churn_level, COUNT(*) AS 人数
FROM churn_analysis
WHERE churn_level IN ('中高风险', '高风险')
GROUP BY customer_segment, churn_level
ORDER BY customer_segment, 人数 DESC;

-- 5.3 挽留优先级排名
SELECT customer_segment
      ,COUNT(*) AS 高流失人数
      ,ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 1) AS 占比
      ,DENSE_RANK() OVER(ORDER BY COUNT(*) DESC) AS 优先级
FROM churn_analysis
WHERE churn_level IN ('中高风险', '高风险')
GROUP BY customer_segment
ORDER BY 优先级;

-- ===========================================================
-- 6. 优惠券策略 SQL 模拟
-- ===========================================================

-- 6.1 各段折扣敏感度
SELECT customer_segment
      ,COUNT(*) AS 客户数
      ,ROUND(AVG(discount_usage_rate), 2) AS 平均折扣使用率
      ,ROUND(AVG(avg_monthly_spend), 2) AS 月均消费
      ,ROUND(AVG(avg_order_value), 2) AS 客单价
      ,ROUND(AVG(CASE WHEN discount_usage_rate > 0.3 THEN avg_monthly_spend END), 2) AS 高敏感消费力
FROM customer_data
GROUP BY customer_segment
ORDER BY 平均折扣使用率 DESC;

-- 6.2 模拟10元券ROI
WITH coupon_sim AS (
    SELECT customer_segment
          ,COUNT(*) AS 客户数
          ,ROUND(AVG(discount_usage_rate), 2) AS 折扣使用率
          ,ROUND(AVG(avg_monthly_spend), 2) AS 月均消费
    FROM customer_data
    GROUP BY customer_segment
)
SELECT customer_segment
      ,客户数, 折扣使用率, 月均消费
      ,ROUND(折扣使用率 * 0.8, 2) AS 领券概率
      ,ROUND(折扣使用率 * 0.8 * 月均消费 * 0.15, 2) AS 预期增量
      ,ROUND(客户数 * 折扣使用率 * 0.8 * 10, 0) AS 总成本
      ,ROUND(客户数 * 折扣使用率 * 0.8 * 月均消费 * 0.15, 0) AS 预期收入
      ,ROUND(客户数 * 折扣使用率 * 0.8 * 月均消费 * 0.15
            / NULLIF(客户数 * 折扣使用率 * 0.8 * 10, 0), 1) AS ROI_倍数
FROM coupon_sim
ORDER BY ROI_倍数 DESC;

-- ===========================================================
-- 7. 业务决策汇总
-- ===========================================================

-- 7.1 客户分层经营策略
SELECT customer_segment
      ,CASE customer_segment
           WHEN 'High_Value' THEN 'VIP客服 + 新品体验 + 一对一维护'
           WHEN 'Loyal' THEN '推荐返利 + 社群运营 + 会员等级'
           WHEN 'Regular' THEN '定向优惠券 + 积分激励 + 交叉销售'
           WHEN 'Occasional' THEN '限时券 + 新客专享 + 新手引导'
       END AS 运营策略
      ,CASE customer_segment
           WHEN 'High_Value' THEN 'A级 - 最高优先级'
           WHEN 'Loyal' THEN 'B级 - 高优先级'
           WHEN 'Regular' THEN 'C级 - 中优先级'
           WHEN 'Occasional' THEN 'D级 - 低优先级'
       END AS 维护级别
FROM (SELECT DISTINCT customer_segment FROM customer_data) segs
ORDER BY 维护级别;

-- 7.2 最终业务建议 KPI
SELECT '高价值客户数' AS 项目, COUNT(*) AS 数值 FROM customer_data WHERE customer_segment = 'High_Value'
UNION ALL
SELECT '高价值年贡献(万)', ROUND(SUM(avg_monthly_spend * 12) / 10000, 0) FROM customer_data WHERE customer_segment = 'High_Value'
UNION ALL
SELECT '高流失风险人数', COUNT(*) FROM churn_analysis WHERE churn_level IN ('中高风险', '高风险')
UNION ALL
SELECT '推荐预算分配(万) 高价值', ROUND(1000000 * MAX(CASE WHEN customer_segment = 'High_Value'
    THEN AVG(avg_monthly_spend*12)/NULLIF(AVG(discount_usage_rate*50+return_rate*30),0) END)
    / SUM(CASE WHEN customer_segment IN ('High_Value','Loyal','Regular','Occasional')
    THEN AVG(avg_monthly_spend*12)/NULLIF(AVG(discount_usage_rate*50+return_rate*30),0) END), 0) / 10000
FROM customer_data
GROUP BY customer_segment;
