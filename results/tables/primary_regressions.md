| spec                           | term         |    coef |   se_unit_cluster |   p_unit_cluster |   nobs | fixed_effects     |   pct_effect |
|:-------------------------------|:-------------|--------:|------------------:|-----------------:|-------:|:------------------|-------------:|
| (1) pooled 2x2 OLS             | treated      |  0.2699 |            0.0445 |           0.0000 |  12190 | none              |     nan      |
| (1) pooled 2x2 OLS             | post         | -0.0117 |            0.0140 |           0.4014 |  12190 | none              |     nan      |
| (1) pooled 2x2 OLS             | treated:post | -0.8617 |            0.0233 |           0.0000 |  12190 | none              |     -57.7558 |
| (1) pooled 2x2 OLS             | Intercept    |  7.7303 |            0.0381 |           0.0000 |  12190 | none              |     nan      |
| (2) TWFE unit + week FE        | treated:post | -0.8644 |            0.0236 |           0.0000 |  12190 | unit, week        |     -57.8697 |
| (3) MAIN unit + market×week FE | treated:post | -0.8518 |            0.0456 |           0.0000 |  12190 | unit, market×week |     -57.3353 |
