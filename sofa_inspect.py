"""
SOFA File Inspector
===================
Inspect all attributes, dimensions, and variables inside a SOFA file.

Usage:
    python sofa_inspect.py <sofa_file>
    python sofa_inspect.py <sofa_file> --var Data.IR
    python sofa_inspect.py <sofa_file> --summary
    python sofa_inspect.py <sofa_file> -o report.txt          # full dump to file
    python sofa_inspect.py <sofa_file> --var Data.IR -o ir.txt # single var to file
"""

import argparse
import sys
import numpy as np
import netCDF4 as nc

# Module-level write target (reassigned to a file when --output is used)
_out = sys.stdout


def _print(*args, **kwargs):
    """Print to the current output target."""
    kwargs.setdefault("file", _out)
    print(*args, **kwargs)


def print_header(title):
    _print(f"\n{'=' * 60}")
    _print(f"  {title}")
    _print(f"{'=' * 60}")


def print_section(title):
    _print(f"\n--- {title} ---")


def _writing_to_file():
    return _out is not sys.stdout


def inspect_global_attributes(ds):
    print_header("GLOBAL ATTRIBUTES")
    for attr in ds.ncattrs():
        val = ds.getncattr(attr)
        _print(f"  {attr}: {val}")


def inspect_dimensions(ds):
    print_header("DIMENSIONS")
    for name, dim in ds.dimensions.items():
        _print(f"  {name}: {len(dim)}  (unlimited={dim.isunlimited()})")


def inspect_variables(ds, verbose=True):
    print_header("VARIABLES")
    for name, var in ds.variables.items():
        print_section(name)
        _print(f"  shape:      {var.shape}")
        _print(f"  dtype:      {var.dtype}")
        _print(f"  dimensions: {var.dimensions}")

        # Variable-level attributes
        for attr in var.ncattrs():
            _print(f"  @{attr}: {var.getncattr(attr)}")

        if verbose:
            data = var[:]
            if isinstance(data, np.ma.MaskedArray):
                data = data.data

            if _writing_to_file():
                # Dump full data when writing to a file
                _print(f"  total elements: {data.size}")
                _print(f"  min={np.nanmin(data):.6g}  max={np.nanmax(data):.6g}  "
                        f"mean={np.nanmean(data):.6g}  std={np.nanstd(data):.6g}")
                np.set_printoptions(threshold=np.inf, linewidth=120)
                _print(f"  data:\n{data}")
                np.set_printoptions()  # reset to defaults
            elif data.size <= 20:
                _print(f"  data: {data}")
            else:
                flat = data.flatten()
                _print(f"  data (first 10): {flat[:10]}")
                _print(f"  data (last  10): {flat[-10:]}")
                _print(f"  min={np.nanmin(data):.6g}  max={np.nanmax(data):.6g}  "
                        f"mean={np.nanmean(data):.6g}  std={np.nanstd(data):.6g}")


def inspect_single_variable(ds, var_name):
    if var_name not in ds.variables:
        _print(f"Variable '{var_name}' not found.")
        _print(f"Available: {list(ds.variables.keys())}")
        return

    var = ds.variables[var_name]
    print_header(f"VARIABLE: {var_name}")
    _print(f"  shape:      {var.shape}")
    _print(f"  dtype:      {var.dtype}")
    _print(f"  dimensions: {var.dimensions}")

    for attr in var.ncattrs():
        _print(f"  @{attr}: {var.getncattr(attr)}")

    data = var[:]
    if isinstance(data, np.ma.MaskedArray):
        data = data.data

    _print(f"\n  Total elements: {data.size}")
    _print(f"  min:  {np.nanmin(data):.6g}")
    _print(f"  max:  {np.nanmax(data):.6g}")
    _print(f"  mean: {np.nanmean(data):.6g}")
    _print(f"  std:  {np.nanstd(data):.6g}")

    if _writing_to_file():
        # Dump full data when writing to a file
        np.set_printoptions(threshold=np.inf, linewidth=120)
        _print(f"\n  Full data:\n{data}")
        np.set_printoptions()  # reset to defaults
    elif data.size <= 100:
        _print(f"\n  Full data:\n{data}")
    else:
        _print(f"\n  First 5 along axis 0:")
        sliced = data[:5]
        _print(f"  {sliced}")
        _print(f"\n  Last 5 along axis 0:")
        sliced = data[-5:]
        _print(f"  {sliced}")


def print_summary(ds):
    print_header("SOFA FILE SUMMARY")

    convention = ds.getncattr("SOFAConventions") if "SOFAConventions" in ds.ncattrs() else "unknown"
    version = ds.getncattr("SOFAConventionsVersion") if "SOFAConventionsVersion" in ds.ncattrs() else "unknown"
    _print(f"  Convention:  {convention} v{version}")

    for attr in ["Title", "DatabaseName", "ListenerShortName", "DateCreated", "DateModified"]:
        if attr in ds.ncattrs():
            _print(f"  {attr}: {ds.getncattr(attr)}")

    _print()

    if "Data.IR" in ds.variables:
        ir = ds.variables["Data.IR"]
        m, r, n = ir.shape
        _print(f"  Measurements:  {m}")
        _print(f"  Receivers:     {r}  (ears)")
        _print(f"  Samples/IR:    {n}")

    if "Data.SamplingRate" in ds.variables:
        sr = ds.variables["Data.SamplingRate"][:]
        unit = ds.variables["Data.SamplingRate"].getncattr("Units") if "Units" in ds.variables["Data.SamplingRate"].ncattrs() else "Hz"
        _print(f"  SamplingRate:  {sr.flatten()[0]} {unit}")

    if "SourcePosition" in ds.variables:
        src = ds.variables["SourcePosition"][:]
        if isinstance(src, np.ma.MaskedArray):
            src = src.data
        _print(f"  SourcePosition range:")
        labels = ["azimuth", "elevation", "distance"]
        for i, label in enumerate(labels):
            col = src[:, i] if src.ndim == 2 else src[i]
            _print(f"    {label}: [{np.nanmin(col):.2f}, {np.nanmax(col):.2f}]")

    _print(f"\n  All variables: {list(ds.variables.keys())}")


def main():
    global _out

    parser = argparse.ArgumentParser(description="Inspect a SOFA file.")
    parser.add_argument("sofa_file", help="Path to the .sofa file")
    parser.add_argument("--var", help="Inspect a single variable in detail")
    parser.add_argument("--summary", action="store_true", help="Print a compact summary only")
    parser.add_argument("-o", "--output", help="Write full inspection (with complete data) to a file")
    args = parser.parse_args()

    outfile = None
    if args.output:
        outfile = open(args.output, "w")
        _out = outfile

    ds = nc.Dataset(args.sofa_file, "r")

    try:
        if args.var:
            inspect_single_variable(ds, args.var)
        elif args.summary:
            print_summary(ds)
        else:
            inspect_global_attributes(ds)
            inspect_dimensions(ds)
            inspect_variables(ds)

        if outfile:
            print(f"Inspection written to {args.output}")
    finally:
        ds.close()
        if outfile:
            outfile.close()
            _out = sys.stdout


if __name__ == "__main__":
    main()
