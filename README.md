# CSTR Designer

**Continuous stirred-tank reactor design, rating and simulation for Windows.**

CSTR Designer is an open-source chemical engineering application for solving coupled material and energy balances in ideal CSTRs. It calculates the reactor volume required for a specified conversion, predicts outlet composition and temperature at a given volume, and explores reactor behavior through steady-state and transient analysis.

Built for chemical engineering students, researchers and practicing engineers, the software provides a guided desktop interface and makes the underlying calculation assumptions explicit.

[Download for Windows](https://github.com/f-ritz/cstr-reactor-sizer/releases/latest) · [Textbook benchmarks](BENCHMARKS.md) · [Source code](https://github.com/f-ritz/cstr-reactor-sizer)

## Capabilities

| Module | Functionality |
| --- | --- |
| **Reactor design** | Size a CSTR for a target conversion. |
| **Performance rating** | Determine conversion, outlet composition, residence time on an inlet flow basis, temperature and heat duty for a specified volume. |
| **Reaction kinetics** | Define multiple, parallel, consecutive or reversible reactions using concentration-based power laws and Arrhenius temperature dependence. |
| **Fluid models** | Constant-flow liquids, ideal gases, and single-vapor PR/SRK cubic equations of state at specified pressure. |
| **Thermal operation** | Isothermal, adiabatic and nonisothermal operation with constant-temperature utility heat exchange. |
| **Steady-state analysis** | Search for distinct solutions of the nonlinear material and energy balances; select individual temperature branches. |
| **Dynamic simulation** | Simulate constant-volume liquid reactor startup using stiff ODE integration. |
| **Stability analysis** | Classify liquid equilibria via eigenvalues; trace jacket-temperature loci and candidate turning points under Tools. |
| **Sensitivity analysis** | Examine conversion and temperature as reactor volume varies. |
| **Reactor networks** | Rate series banks, parallel branches and whole-effluent recycle under Tools > Reactor network. |
| **Nonideal mixing and RTD** | Rate liquid tanks-in-series with bypass/dead volume; plot residence-time distributions and fit tracer moments. |
| **Operating-point optimization** | Search volume and temperature bounds to minimize volume or maximize conversion, net product yield or selectivity with a minimum conversion constraint. Isothermal only. |
| **Graphical flowsheet** | Build, edit, solve and save series/parallel reactor banks and recycle visually; inspect individual vessels and export a report. |
| **Project management** | Save and load JSON cases; export calculation reports and CSV analysis data. |

## Engineering basis

Two standard chemical engineering textbooks provide the principal theoretical references:

- **H. Scott Fogler — _Essentials of Chemical Reaction Engineering_, 2nd edition (2018).** The reaction engineering methodology covers CSTR mole balances, reaction kinetics, stoichiometry, multiple reactions, energy balances and nonisothermal reactor analysis. Seven selectable cases are derived from six worked examples in the book.
- **J. M. Smith, H. C. Van Ness, M. M. Abbott and M. T. Swihart — _Introduction to Chemical Engineering Thermodynamics_, 8th edition.** The thermodynamic framework informs the open-system energy balance, ideal and cubic-gas volumetric models, heat capacities, formation enthalpies and reaction heat calculations.

The software implements these equations independently. Fogler's worked examples are used for numerical verification; the thermodynamics textbook is a theoretical reference, not a claim of exhaustive textbook validation.

## Verified textbook benchmarks

The current suite contains 52 automated tests, retaining all 27 original tests, including regression against seven Fogler cases. Those seven cases are available directly from the application's example selector, with source references and expected results shown in the interface.

| Fogler example | Published reference | Calculated result |
| --- | ---: | ---: |
| 5-2(a) — volume design | 5,538 L | 5,538.46 L |
| 5-2(b) — one parallel branch | 81% | 81.31% |
| 8-4 — consecutive reactions | 3.16 h space time | 3.162 h |
| 8-6 — complex reactions | 73% conversion | 73.37% |
| 12-3 — adiabatic operation | 613 °R | 613.52 °R |
| 12-4 — cooling coil | 563.7 °R; 36.4% | 563.53 °R; 36.12% |
| 12-6 — multiple steady states | 5 distinct states | 5 distinct states |

In Example 12-6, all five steady-state temperatures agree with the printed values within 2 K, with outlet concentrations within 0.0025 mol/L. Example 12-3 contains a discrepancy between the printed graphical conversion and its final equations; the solver is verified against the independently evaluated equations instead.

See **[BENCHMARKS.md](BENCHMARKS.md)** for the full comparison, page numbers, unit conversions and numerical tolerances.

The network solver additionally reproduces both branches of Fogler Example 5-2(b), using the rounded 3.62 L/s per branch and equal 3,028 L volumes. Other network tests use independently derived analytical references.

## Download

Open [Releases](https://github.com/f-ritz/cstr-reactor-sizer/releases) and select the latest available release.

| Package | Instructions |
| --- | --- |
| CSTR-Designer-Setup-x64.exe | Run the installer; launch CSTR Designer from the Start menu. |
| CSTR-Designer-Portable-x64.zip | Extract the entire archive to a folder and run CSTRDesigner.exe. Keep the accompanying files together. |

Publisher: **Fritz Wolfram**. Windows 10/11 x64. No Python installation or internet connection is required for either packaged distribution. Binaries are unsigned (the publisher field is not a signing certificate); verify that the download originates from this repository before running it. The build workflow also publishes downloadable artifacts under Actions.

For cubic gas calculations choose Peng–Robinson or Soave–Redlich–Kwong in Setup and enter critical temperature (K), critical pressure (bar), and acentric factor in Components. The model uses classical quadratic mixing (binary interaction parameters zero), the largest admissible root and ideal-gas reference enthalpies with a cubic residual enthalpy correction. No fugacity, flash or phase stability calculations are included; restricted to single vapor phase. Tools > Cubic EOS properties reproduces Smith et al. Problem 3.46(d,e) inputs. Cubic EOS is not supported in reactor networks.

## Graphical flowsheet

Choose **Tools > Graphical flowsheet**. Add or reorder series banks, add parallel reactors, select a vessel in the diagram, edit its volume and optionally enter bank split fractions and branch temperatures, then apply. Set the recycle percentage and solve. The diagram displays reactor temperatures and the result table shows local conversion and outlet flow. Save/open a flowsheet JSON including the active reactor chemistry and operating case, or export an independent calculation report. Branches share chemistry, pressure and thermal mode; total UA is distributed by volume. Topology is intentionally restricted to sequential banks of parallel CSTRs and a whole-effluent recycle; arbitrary connections, separators, pressure changes and cubic-gas network mixing are not supported.

## Quick start

1. Open **Setup** and use the preloaded Fogler Example 5-2(a), or select another published benchmark or demonstration.
2. Select **Design** to find the volume required for a specified conversion, or **Rating** to evaluate a specified reactor volume.
3. On **Components**, enter the inlet molar flow of each species (including products and inerts) and consistent thermodynamic properties.
4. On **Reactions**, define stoichiometry and kinetics. Double-click any row to edit it.
5. Click **Solve reactor**. Review the outlet stream, heat duty, conversion, volume, and maximum normalized residual. If multiple candidates are found, choose one from the dropdown.
6. On **Analysis**, simulate liquid startup or vary reactor volume. Export a CSV or a calculation report. Save your input case as JSON from File.

### A first worked example

The default is Fogler Example 5-2(a), using the rounded substitution in the worked solution: 58 mol/s ethylene oxide at 7.2 L/s, excess water, and apparent first-order kinetics at 55 °C. At 80% conversion, click Solve to obtain 5,538.46 L and 46.4 mol/s ethylene glycol. The app shows the reference and published result on Setup and Results; the isothermal benchmark concerns material balances, not heat duty. See [BENCHMARKS.md](BENCHMARKS.md).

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

For gas models, temperature and pressure are used to calculate volume flow; no gas holdup, pressure control or gas transient model is implemented. Reversible reaction constants are supplied independently; the program does not enforce thermodynamic consistency or calculate equilibrium constants from Gibbs energy.

## Validation and limitations

The test suite compares results with analytical first-order, second-order, reversible, parallel and consecutive reaction cases, expanding ideal-gas stoichiometry, heat duties and adiabatic/jacket balances, transient analytical solutions and JSON round trips. It also checks seven selectable cases from six worked examples in Fogler with explicit source references, published outputs and rounding tolerances. See [BENCHMARKS.md](BENCHMARKS.md) for the verification table, including an inconsistency in the printed Example 12-3 result. The solver uses bounded residual checks, root polishing and fixed-temperature seeds for nonisothermal branches. Multistart may miss solutions, especially near turning points; a converged candidate does not establish stability. Volume sweeps follow the nearest-temperature candidate and can jump between branches.

No built-in chemical property database, activity coefficients, phase equilibrium, dynamics of gas reactors, mechanical/safety sizing, catalyst transport limitation, plant-wide economic optimization or arbitrary flowsheet topology is included. Use only within the assumptions above; independently verify process designs and obtain appropriate engineering and safety review.

## Run from source

Python 3.12 or a compatible Python version with Tkinter installed. For the same window icon when running from source on Windows, install Pillow and run `python tools/make_icon.py` before launching.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Run numerical tests with `python -m unittest discover -s tests -v`. On a desktop session, `python main.py --smoke-test` opens the actual GUI and solves the default example.

## License

MIT. See [LICENSE](LICENSE).

