| spec                           | term         |    coef |   se_unit_cluster |   p_unit_cluster |   nobs | fixed_effects     |   pct_effect |
|:-------------------------------|:-------------|--------:|------------------:|-----------------:|-------:|:------------------|-------------:|
| (1) pooled 2x2 OLS             | treated      | -0.0784 |            0.0401 |           0.0503 |   9397 | none              |     nan      |
| (1) pooled 2x2 OLS             | post         | -0.0579 |            0.0168 |           0.0006 |   9397 | none              |     nan      |
| (1) pooled 2x2 OLS             | treated:post |  0.4372 |            0.0229 |           0.0000 |   9397 | none              |      54.8312 |
| (1) pooled 2x2 OLS             | Intercept    |  7.8705 |            0.0340 |           0.0000 |   9397 | none              |     nan      |
| (2) TWFE unit + week FE        | treated:post |  0.4397 |            0.0228 |           0.0000 |   9397 | unit, week        |      55.2319 |
| (3) MAIN unit + market×week FE | treated:post |  0.4292 |            0.0326 |           0.0000 |   9397 | unit, market×week |      53.6015 |
