## CSTR Designer 1.0.1

- Fixed the title-bar and child-window icon; Windows now uses the packaged CSTR tank icon.
- Publisher metadata: **Fritz Wolfram**, including the EXE version resource, setup executable, and Installed Apps entry. The binaries remain unsigned.
- Seven selectable Fogler worked-example benchmarks covering sizing, excess-reactant modeling, consecutive and complex reactions, adiabatic/cooling-coil balances, and five distinct steady states.
- Published reference values displayed in Setup and Results for unmodified examples. The default is Fogler Example 5-2(a). See the README and BENCHMARKS.md for citations, rounding tolerances and the Example 12-3 printed-answer discrepancy.
- Improved nonlinear solver recovers all five steady states of Example 12-6 and verifies residuals. Apparent zero-order excess reactants may participate in steady-state balance calculations; their transient simulation remains unsupported.
- Automated tests expand to 27, including verified Windows install and publisher metadata checks in CI.

Download the setup executable to install or upgrade in place, or extract the portable ZIP. No Python installation is required.
