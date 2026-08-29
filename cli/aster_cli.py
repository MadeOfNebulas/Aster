#!/usr/bin/env python3
"""
Aster CLI — command-line star enhancement using the Aster processing engine.

Wraps the processing functions from Aster_v1.3.0.py for headless FITS-to-FITS
workflows without requiring Siril or a display server.

Requirements: numpy, scipy, astropy (same as Aster minus PyQt6 and sirilpy).
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import sys
import types

import numpy as np


def _setup_mocks():
    """Mock sirilpy and (if absent) PyQt6 so the Aster module loads without
    those runtime dependencies. The CLI never touches the GUI classes."""
    mock = types.ModuleType("sirilpy")
    mock.ensure_installed = lambda *a, **kw: None
    mock.SirilInterface = type("SirilInterface", (), {})
    sys.modules["sirilpy"] = mock

    try:
        import PyQt6  # noqa: F401
        return
    except ImportError:
        pass

    class _QtMeta(type):
        def __getattr__(cls, name):
            return cls

    class _QtBase(metaclass=_QtMeta):
        def __init__(self, *a, **kw):
            pass

        def __getattr__(self, name):
            return _QtBase()

    class _QtModule(types.ModuleType):
        def __init__(self, name):
            super().__init__(name)
            self.__file__ = f"<mock:{name}>"
            self.__path__ = []
            self.__package__ = name

        def __getattr__(self, name):
            if name.startswith("_"):
                raise AttributeError(name)
            return type(name, (_QtBase,), {"__module__": self.__name__})

    for mod in ("PyQt6", "PyQt6.QtCore", "PyQt6.QtGui", "PyQt6.QtWidgets"):
        sys.modules[mod] = _QtModule(mod)


def _load_aster():
    cli_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(cli_dir)
    aster_path = os.path.join(repo_root, "Aster_v1.3.0.py")
    if not os.path.isfile(aster_path):
        sys.exit(f"Error: cannot find {aster_path}")
    spec = importlib.util.spec_from_file_location("aster_engine", aster_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["aster_engine"] = mod
    spec.loader.exec_module(mod)
    return mod


_setup_mocks()
_aster = _load_aster()

from astropy.io import fits


def _progress(text: str, value: int) -> None:
    print(f"  [{value:3d}%] {text}")


def main() -> int:
    p = argparse.ArgumentParser(
        prog="aster_cli",
        description="Aster CLI — star glow and diffraction spike enhancement for FITS images.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  # Subtle glow on a stretched star mask
  python cli/aster_cli.py stars.fits -o enhanced.fits --glow

  # Glow + Newtonian spikes on a linear star layer
  python cli/aster_cli.py stars.fits -o enhanced.fits --linear --logd 9 \\
      --glow --glow-radius 12 --spikes --spike-length 300

  # JWST-style spikes with spectral diffraction
  python cli/aster_cli.py stars.fits -o enhanced.fits \\
      --spikes --spike-type JWST --spike-length 500 --spectral
""",
    )

    p.add_argument("input", help="Input stars-only FITS file")
    p.add_argument("-o", "--output", required=True, help="Output FITS path")
    p.add_argument("--overwrite", action="store_true",
                   help="Overwrite output if it exists")

    mode = p.add_argument_group("input mode")
    mode.add_argument("--linear", action="store_true",
                      help="Treat input as linear (unstretched); "
                           "applies temporary Rational LogD")
    mode.add_argument("--logd", type=float, default=9.0,
                      help="Rational LogD stretch value for linear mode "
                           "(default: 9.0)")

    det = p.add_argument_group("star detection")
    det.add_argument("--detection-black", type=float, default=0.20,
                     help="Detection black point (default: 0.20)")
    det.add_argument("--detection-white", type=float, default=0.90,
                     help="Detection white point (default: 0.90)")

    glow = p.add_argument_group("glow")
    glow.add_argument("--glow", action="store_true", help="Enable star glow")
    glow.add_argument("--glow-blur", default="Moffat",
                      choices=["Gaussian", "Multi-scale Gaussian", "Moffat",
                               "Triangle", "Box", "Disk"],
                      help="Blur kernel type (default: Moffat)")
    glow.add_argument("--glow-radius", type=float, default=10.0,
                      help="Glow radius in pixels (default: 10.0)")
    glow.add_argument("--glow-diameter", type=float, default=15.0,
                      help="Minimum star diameter for glow (default: 15.0)")
    glow.add_argument("--glow-feather", type=float, default=20.0,
                      help="Diameter cutoff feather (default: 20.0)")
    glow.add_argument("--glow-strength", type=float, default=0.50,
                      help="Glow strength 0-2 (default: 0.50)")
    glow.add_argument("--glow-gamma", type=float, default=0.70,
                      help="Glow gamma 0.1-3.0 (default: 0.70)")
    glow.add_argument("--glow-blend", type=float, default=100.0,
                      help="Glow blend percent (default: 100)")

    spk = p.add_argument_group("spikes")
    spk.add_argument("--spikes", action="store_true",
                     help="Enable diffraction spikes")
    spk.add_argument("--spike-type", default="Newtonian",
                     choices=["Newtonian", "JWST"],
                     help="Spike pattern (default: Newtonian)")
    spk.add_argument("--spike-diameter", type=float, default=20.0,
                     help="Minimum star diameter for spikes (default: 20.0)")
    spk.add_argument("--spike-feather", type=float, default=30.0,
                     help="Spike diameter cutoff feather (default: 30.0)")
    spk.add_argument("--spike-strength", type=float, default=None,
                     help="Spike strength 0-2 (default: 0.80 non-linear, "
                          "1.50 linear)")
    spk.add_argument("--spike-length", type=float, default=400.0,
                     help="Spike length in pixels (default: 400.0)")
    spk.add_argument("--spike-width", type=float, default=1.0,
                     help="Spike line width in pixels (default: 1.0)")
    spk.add_argument("--spike-angle", type=float, default=0.0,
                     help="Spike rotation angle in degrees (default: 0.0)")
    spk.add_argument("--spike-blend", type=float, default=100.0,
                     help="Spike blend percent (default: 100)")

    spec = p.add_argument_group("spectral diffraction")
    spec.add_argument("--spectral", action="store_true",
                      help="Enable spectral diffraction on spikes")
    spec.add_argument("--spectral-strength", type=float, default=100.0,
                      help="Spectral strength percent (default: 100)")
    spec.add_argument("--spectral-saturation", type=float, default=150.0,
                      help="Spectral saturation percent (default: 150)")

    sec = p.add_argument_group("secondary spikes (Newtonian only)")
    sec.add_argument("--secondary", action="store_true",
                     help="Enable secondary spikes at +45 degrees")
    sec.add_argument("--secondary-diameter", type=float, default=20.0,
                     help="Min diameter for secondary spikes (default: 20.0)")
    sec.add_argument("--secondary-feather", type=float, default=10.0,
                     help="Secondary feather (default: 10.0)")
    sec.add_argument("--secondary-strength", type=float, default=0.40,
                     help="Secondary strength (default: 0.40)")
    sec.add_argument("--secondary-length", type=float, default=80.0,
                     help="Secondary length in pixels (default: 80.0)")
    sec.add_argument("--secondary-width", type=float, default=4.0,
                     help="Secondary width in pixels (default: 4.0)")

    args = p.parse_args()

    if not args.glow and not args.spikes:
        p.error("Enable at least one effect: --glow and/or --spikes")

    if not os.path.isfile(args.input):
        p.error(f"Input file not found: {args.input}")

    if os.path.isfile(args.output) and not args.overwrite:
        p.error(
            f"Output already exists: {args.output} (use --overwrite to replace)"
        )

    spike_strength = args.spike_strength
    if spike_strength is None:
        spike_strength = 1.50 if args.linear else 0.80

    # --- Load ---
    print(f"Loading {args.input}")
    data = np.asarray(fits.getdata(args.input))
    header = fits.getheader(args.input)

    hwc, layout = _aster.canonical_hwc(data)
    rgb, scale = _aster.normalize_image(hwc)
    if rgb.shape[2] == 4:
        rgb = rgb[..., :3]

    print(
        f"  Image: {rgb.shape[1]}x{rgb.shape[0]}, "
        f"{rgb.shape[2]} ch, dtype={data.dtype}"
    )

    # --- Prepare ---
    if args.linear:
        print(f"  Linear mode: temporary Rational LogD {args.logd}")
        processing_base = _aster.rational_logd_preview(rgb, args.logd)
    else:
        processing_base = rgb

    # --- Process ---
    print("Processing...")
    result, _, _, _ = _aster.make_effects(
        processing_base,
        args.detection_black,
        args.detection_white,
        glow_enabled=args.glow,
        glow_parameters={
            "min_diameter": args.glow_diameter,
            "feather": args.glow_feather,
            "radius": args.glow_radius,
            "strength": args.glow_strength,
            "gamma": args.glow_gamma,
            "blur_mode": args.glow_blur,
            "blend": args.glow_blend / 100.0,
        },
        spikes_enabled=args.spikes,
        spike_parameters={
            "min_diameter": args.spike_diameter,
            "feather": args.spike_feather,
            "strength": spike_strength,
            "length": args.spike_length,
            "width": args.spike_width,
            "angle": args.spike_angle,
            "blend": args.spike_blend / 100.0,
            "spike_type": args.spike_type,
            "spectral": args.spectral,
            "spectral_strength": args.spectral_strength / 100.0,
            "spectral_position": 0.28,
            "spectral_spread": 0.18,
            "spectral_saturation": args.spectral_saturation / 100.0,
            "spectral_smoothness": 0.91,
            "per_arm_variation": 0.04,
        },
        secondary_enabled=args.secondary,
        secondary_parameters={
            "min_diameter": args.secondary_diameter,
            "feather": args.secondary_feather,
            "strength": args.secondary_strength,
            "length": args.secondary_length,
            "width": args.secondary_width,
            "angle": args.spike_angle,
            "blend": args.spike_blend / 100.0,
        },
        progress_callback=_progress,
        linear_mode=False,
        progressive_linear_spikes=args.linear,
    )

    # --- Reverse stretch for linear ---
    if args.linear:
        print("  Reversing Rational LogD stretch...")
        result = _aster.inverse_rational_logd(result, args.logd)

    # --- Write ---
    output = _aster.denormalize_image(result, scale)
    output = _aster.restore_layout(output, layout)

    header["HISTORY"] = "Aster CLI v1.3.0 star enhancement"
    if args.glow:
        header["HISTORY"] = (
            f"  Glow: blur={args.glow_blur} radius={args.glow_radius} "
            f"strength={args.glow_strength} gamma={args.glow_gamma}"
        )
    if args.spikes:
        header["HISTORY"] = (
            f"  Spikes: type={args.spike_type} length={args.spike_length} "
            f"strength={spike_strength}"
        )
    if args.linear:
        header["HISTORY"] = f"  Linear mode: LogD={args.logd}"

    fits.writeto(args.output, output, header=header, overwrite=args.overwrite)
    print(f"Done — written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
