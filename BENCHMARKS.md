# Fogler benchmark validation

Source: H. Scott Fogler, *Essentials of Chemical Reaction Engineering*, 2nd edition, Prentice Hall (2018). Page numbers refer to the printed book, not PDF offsets. The application and test code implement the general conservation equations independently; inputs and published numerical answers are used as reference values. No textbook prose, illustrations or PDFs are distributed.

All seven cases are selectable from Setup. Four earlier synthetic demonstrations remain available for ordinary exploration. The published reference is shown in Setup and Results while an unmodified benchmark is loaded. The comparison does not apply after changing inputs.

| Example | Published reference | Computed result (v1.0.1) | Validation |
|---|---|---|---|
| 5-2(a), pp. 165–167 | Volume 5,538 L at 80% conversion; product 46.4 mol/s | 5,538.46 L; 80.0%; 46.4 mol/s | Volume within 1 L |
| 5-2(b), pp. 167–168 | 81% conversion in each 800-gal parallel branch | 81.307%; 3,028 L per branch | Conversion within 0.5 percentage point |
| 8-4, pp. 314–316 | Space time 3.16 h; concentrations 0.78, 0.75, 0.47 M; conversion 61%; selectivity 1.60 | 3.16228 h; 0.77485, 0.75049, 0.47465 M; 61.257%; selectivity 1.581 | Concentrations within 0.007 M; space time within 0.005 h |
| 8-6, pp. 323–325 | Concentrations 0.53, 0.085, 0.19, 0.25 M; conversion 73%; selectivity 0.75 | 0.53265, 0.08480, 0.19298, 0.25487 M; 73.367%; selectivity 0.75715 | Concentrations within 0.006 M; selectivity within 0.01 |
| 12-3, pp. 596–600 | Printed graphical answer 613 °R, 83%; final equations E12-3.10 and E12-3.14 independently give 613.65 °R and 85.73% | 613.52 °R (340.85 K); 85.67%; zero heat duty | Equation solution within 0.3 °R and 0.3 percentage point; **printed conversion disagrees** |
| 12-4, pp. 600–602 | 563.7 °R, 36.4% | 563.526 °R (313.070 K), 36.12% | Within 0.3 °R and 0.4 percentage point |
| 12-6, pp. 614–617, Table E12-6.2 | Five steady-state temperatures: 310, 363, 449, 558, 677 K | 311.09, 363.07, 449.33, 559.00, 676.35 K | Exactly 5 distinct solutions; each within 2 K, each concentration within 0.0025 M |

All accepted solutions are also checked against a maximum scaled conservation residual of 1e-7.

## Example 12-6: all five branches

| Branch | Book T (K) | App T (K) | Book CA / CB / CC (mol/L) | App CA / CB / CC (mol/L) |
|---|---:|---:|---|---|
| 1 | 310 | 311.087 | 0.285 / 0.015 / 0 | 0.283115 / 0.016885 / ~0 |
| 2 | 363 | 363.072 | 0.189 / 0.111 / 0 | 0.188597 / 0.111403 / ~0 |
| 3 | 449 | 449.329 | 0.033 / 0.265 / 0.002 | 0.032507 / 0.266922 / 0.000571 |
| 4 | 558 | 559.004 | 0.004 / 0.163 / 0.132 | 0.004084 / 0.163817 / 0.132099 |
| 5 | 677 | 676.347 | 0.001 / 0.005 / 0.294 | 0.000880 / 0.005371 / 0.293749 |

Book values are rounded tabulated results rather than exact roots. Tests allow a stated numerical tolerance, and retain the original printed values as independent references. Candidate count agreement in this case does not prove exhaustive root discovery in arbitrary systems or establish dynamic stability.

## Model mapping and source caveats

- Example 5-2 uses the book's rounded 7.2 L/s and 0.0052 s^-1, not the more precise values before rounding; the 55 °C kinetics are from Example 5-1. Part (b) models one of two equal independent branches, in the original single-vessel comparison; v1.1 additionally tests the full parallel network. Excess water is consumed stoichiometrically with apparent zero-order kinetics. No reference thermophysical data for these isothermal examples are supplied; heat duty is not validated.
- Example 8-4 specifies space time and inlet concentration rather than a flow/volume combination. A 1 L/h normalization is used. Concentrations and space time are invariant to that arbitrary basis. The reported yield is not used because the text gives differing rounded yield values.
- Example 8-6 uses species disappearance rates, so reaction 2's coefficient is divided by its stoichiometric consumption coefficient of C (3) when mapped to a reaction-event rate.
- Examples 12-3 and 12-4 use the final printed equations, which specify a heat of reaction of -36,400 Btu/lb-mol at 528 °R and an activation-temperature factor of 16,306 °R. Conversion at the adiabatic intersection is inconsistent with the printed graphical 83% answer; the regression independently solves the two stated equations instead. Both app and book identify an adiabatic temperature above the example's stated limit of 585 °R (325 K). This is a textbook comparison, not an operating recommendation.
- Example 12-6 uses standard calorie-to-joule conversion, the printed reference rates, and 330 K for the coolant temperature as used in the worked solution. Small deviations from the table are expected given its precision. The improved solver uses isothermal seeds across the allowable temperature interval and checks the coupled material and energy balance for each candidate.
- Only steady-state, single-phase cases compatible with the present model are included. Other Fogler problems with tabulated rates, more complex series-connected vessels, detailed thermodynamic equilibria, or more complex dynamics are not represented as implemented features.

## Run validation

```text
python -m unittest discover -s tests -v
```

The Fogler regressions are in `tests/test_fogler.py`. The Windows workflow also verifies the application GUI, packaged executable and per-user installation.

## Additional stability verification

The five calculated Example 12-6 states yield stable, unstable, stable, unstable, stable local classifications under the constant-volume liquid model. This classification is a computed result, not a quoted textbook answer. Analytical first-order eigenvalues and energy closure along the jacket locus are also tested.

## Cubic EOS textbook exercise

Smith, Van Ness, Abbott and Swihart, 8th ed., Table 3.1 and Problem 3.46(d,e), p. 125: SF6 at 348.15 K and 15 bar, Tc = 318.7 K, Pc = 37.6 bar, acentric factor = 0.286. PR computes Z = 0.88176026, V = 1.7016093 L/mol; SRK computes Z = 0.89491707, V = 1.7269991 L/mol. The values were independently verified using the fixed-point equation (3.48), not claimed as published numerical answers.

## Nonideal mixing and RTD checks

Fogler question Q5-5B, chapter 5, extends Example 5-2 to three 800-US-gallon CSTRs in series. At the rounded fresh flow 7.2 L/s and rate constant 0.0052 1/s, the independent formula X = 1 - (1 + kV/q)^(-3) provides the reference for the regression (not a printed solution). RTD exponential and gamma normalization/moment checks are analytical. Chapters 16–18 are listed as online chapters and are not included in the supplied printed-edition PDF.

## Optimization checks

Example 8-4 (pp. 314–316): the isothermal optimizer independently searches for maximum intermediate B yield in two consecutive first-order reactions. It finds space time 3.16228 h and B concentration about 0.75049 mol/L, in agreement with the published 3.16 h and 0.75 mol/L. The minimum-volume constraint is also compared with the analytical first-order design equation.
