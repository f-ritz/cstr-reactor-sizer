# CSTR Designer

A Windows desktop application for the process design and simulation of continuous stirred-tank reactors (CSTRs). Designed for use by engineering students and professionals who need transparent, reproducible preliminary calculations.

## Download

Open [Releases](https://github.com/f-ritz/cstr-reactor-sizer/releases) and select the latest available release.

| Package | Instructions |
| --- | --- |
| CSTR-Designer-Setup-x64.exe | Run the installer; launch CSTR Designer from the Start menu. |
| CSTR-Designer-Portable-x64.zip | Extract the entire archive to a folder and run CSTRDesigner.exe. Keep the accompanying files together. |

Publisher: **Fritz Wolfram**. Windows 10/11 x64. No Python installation or internet connection is required for either packaged distribution. Binaries are unsigned (the publisher field is not a signing certificate); verify that the download originates from this repository before running it. The build workflow also publishes downloadable artifacts under Actions.

## Quick start

1. Open **Setup** and use the preloaded Fogler Example 5-2(a), or select another published benchmark or demonstration.
2. Select **Design** to find the volume required for a specified conversion, or **Rating** to evaluate a specified reactor volume.
3. On **Components**, enter the inlet molar flow of each species (including products and inerts) and consistent thermodynamic properties.
4. On **Reactions**, define stoichiometry and kinetics. Double-click any row to edit it.
5. Click **Solve reactor**. Review the outlet stream, heat duty, conversion, volume, and maximum normalized residual. If multiple candidates are found, choose one from the dropdown.
6. On **Analysis**, simulate liquid startup or vary reactor volume. Export a CSV or a calculation report. Save your input case as JSON from File.

### A first worked example

The default is Fogler Example 5-2(a), using the rounded substitution in the worked solution: 58 mol/s ethylene oxide at 7.2 L/s, excess water, and apparent first-order kinetics at 55 °C. At 80% conversion, click Solve to obtain 5,538.46 L and 46.4 mol/s ethylene glycol. The app shows the reference and published result on Setup and Results; the isothermal benchmark concerns material balances, not heat duty. See [BENCHMARKS.md](BENCHMARKS.md).

## Features

- Design and rating calculations for arbitrary single-phase reaction networks.
- Irreversible and reversible concentration power laws with Arrhenius temperature dependence.
- Constant-volumetric-flow liquid or ideal-gas flow model at fixed absolute pressure.
- Isothermal heat duty, adiabatic outlet temperature, and constant-temperature utility exchange through UA.
- Numerical multistart search for multiple steady-state candidates.
- Constant-volume liquid startup with stiff ODE integration; volume sensitivity analysis.
- Editable species and reaction lists, guided defaults, persistent JSON input cases, text reports and CSV export.

## Model and units

Each reaction j has a signed stoichiometric coefficient for each species i and a forward-minus-reverse rate per reactor volume. Steady-state material balances are:

```text
F_in,i - F_out,i + V sum_j(nu_ij r_j) = 0
C_i = F_out,i / q_out
q_out = q_in (incompressible liquid)
q_out = F_total R T / P (ideal gas)
```

Rate constants are specified at a reference temperature, with optional activation energies:

```text
k(T) = k_ref exp[(Ea/R)(1/T_ref - 1/T)]
r_j = k_forward(T) product(C_i^alpha_ij)
    - k_reverse(T) product(C_i^beta_ij)
```

Use negative stoichiometric coefficients for reactants and positive coefficients for products, for example `A: -1; B: 1`. Blank order fields use stoichiometric exponents. Explicit order fields specify exponents, not stoichiometry; other species have order zero. Explicit apparent zero-order consumed species are supported in steady-state calculations only if the species remains present at the outlet; the user must establish excess and validate applicability of the rate law. Transient simulation is disabled for these cases. Arbitrary expressions, inhibition terms and negative-order or depletion-limited zero-order kinetics are not supported.

| Input | Unit |
| --- | --- |
| Species molar flow | mol/s |
| Liquid volume flow | L/s |
| Reactor volume | L |
| Pressure | bar absolute |
| Temperature | K |
| Concentration | mol/L |
| Reaction rate | mol/(L·s) |
| Activation energy | kJ/mol |
| Reference enthalpy at 298.15 K | kJ/mol |
| Constant molar heat capacity | J/(mol·K) |
| UA | W/K |

For total order n, the numerical rate constant uses (mol/L)^(1−n)/s. Reverse order can differ from forward order. All balances are normalized internally; the reported maximum scaled residual is dimensionless. Verify each reaction's atomic balance independently; the app does not include chemical formulas or infer elemental balance.

The energy balance is heat input minus outlet-minus-inlet enthalpy flow, neglecting shaft work, kinetic and potential energy. The model uses h_i(T) = h_i(298.15 K) + Cp_i(T−298.15 K), with consistent reference enthalpies (e.g., standard formation enthalpies). Reaction enthalpies follow from the species properties. Jacket heat input is UA(T_jacket−T_reactor); adiabatic heat input is zero. Positive heat duty adds heat to the reacting fluid. Isothermal means a prescribed, uniform reactor temperature, which may differ from inlet temperature.

Startup is available only for constant-volume, constant-flow liquids. Initial concentrations equal the feed concentrations; initial temperature is the inlet temperature, or setpoint for isothermal operation. Solver limits stop thermal startup and are numerical bounds, **not physical safety thresholds**.

For ideal gas, temperature and pressure are used to calculate volume flow; no gas holdup, pressure control or gas transient model is implemented. Reversible reaction constants are supplied independently; the program does not enforce thermodynamic consistency or calculate equilibrium constants from Gibbs energy.

## Validation and limitations

The test suite compares results with analytical first-order, second-order, reversible, parallel and consecutive reaction cases, expanding ideal-gas stoichiometry, heat duties and adiabatic/jacket balances, transient analytical solutions and JSON round trips. It also checks seven selectable cases from six worked examples in Fogler with explicit source references, published outputs and rounding tolerances. See [BENCHMARKS.md](BENCHMARKS.md) for the verification table, including an inconsistency in the printed Example 12-3 result. The solver uses bounded residual checks, root polishing and fixed-temperature seeds for nonisothermal branches. Multistart may miss solutions, especially near turning points; a converged candidate does not establish stability. Volume sweeps follow the nearest-temperature candidate and can jump between branches.

No built-in chemical property database, nonideal equation of state, activity coefficients, phase equilibrium, dynamics of gas reactors, mechanical/safety sizing, catalyst transport limitation, plant optimization or linked-reactor flowsheet is included. Use only within the assumptions above; independently verify process designs and obtain appropriate engineering and safety review.

## Run from source

Python 3.12 or a compatible Python version with Tkinter installed. For the same window icon when running from source on Windows, install Pillow and run `python tools/make_icon.py` before launching.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Run numerical tests with `python -m unittest discover -s tests -v`. On a desktop session, `python main.py --smoke-test` opens the actual GUI and solves the default example.

## References

- H. Scott Fogler, *Essentials of Chemical Reaction Engineering*, 2nd ed., Prentice Hall, 2018. Chapters 1–6, 8, 11–13.
- J. M. Smith, H. C. Van Ness, M. M. Abbott and M. T. Swihart, *Introduction to Chemical Engineering Thermodynamics*, 8th ed. Chapters 2–4.

The implementation is original and uses the general physical equations; the textbooks are not bundled.

## License

MIT. See [LICENSE](LICENSE).
