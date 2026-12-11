from typing import Dict, Any, Optional
from cets_mmcif.models.categories import EmImaging

# CETS `Instrument.electron_source` (ElectronSource enum) -> mmCIF
# `_em_imaging.electron_source` controlled-vocabulary value. mmCIF has no
# distinct value for a cold FEG, so it is folded into FIELD EMISSION GUN.
ELECTRON_SOURCE_TO_MMCIF = {
    "FEG": "FIELD EMISSION GUN",
    "cold_FEG": "FIELD EMISSION GUN",
    "LaB6": "LAB6",
    "tungsten": "TUNGSTEN HAIRPIN",
}


def extract_em_imaging(
    region: Dict[str, Any],
    dataset_name: str,
    region_index: int,
    instrument: Optional[Dict[str, Any]] = None,
    acquisition_session: Optional[Dict[str, Any]] = None,
) -> Optional[EmImaging]:
    """
    Extract em_imaging data from a CETS region.

    Args:
        region: CETS region dictionary
        dataset_name: Entry ID for the dataset
        region_index: Index of the region (1-based)
        instrument: The CETS Instrument used for this region's tilt series
            (resolved via TiltSeries.acquisition_session_id -> AcquisitionSession
            -> Instrument), or None if it could not be resolved.
        acquisition_session: The CETS AcquisitionSession for this region's tilt
            series, or None if it could not be resolved.

    Returns:
        EmImaging model instance, or None if no tilt series data

    Note:
        Several mandatory OneDep fields are not available in CETS:

        - microscope_model: Passed through as-is from Instrument.microscope_model
          when available. mmCIF constrains this to a fixed controlled vocabulary
          (e.g. "FEI TITAN KRIOS"); CETS stores free text (e.g. "Titan Krios G4"),
          so a value that isn't an exact dictionary match will still need manual
          correction before deposition. None if no instrument could be resolved.

        - illumination_mode: FLOOD BEAM is the standard for conventional
          cryo-ET. SPOT SCAN is only used for STEM tomography. Defaulting
          to FLOOD BEAM is correct for the vast majority of datasets.

        - specimen_id: Foreign key to em_specimen (id=1). Hardcoded to "1"
          as a conventional placeholder since em_specimen is generated
          separately with id=1.
    """
    tilt_series_list = region.get("tilt_series", [])
    if not tilt_series_list:
        return None

    tilt_series = tilt_series_list[0]
    images = tilt_series.get("images", [])

    if not images:
        return None

    tilt_angles = [
        img.get("nominal_tilt_angle", 0)
        for img in images
        if img.get("nominal_tilt_angle") is not None
    ]

    tilt_angle_min = min(tilt_angles) if tilt_angles else None
    tilt_angle_max = max(tilt_angles) if tilt_angles else None

    electron_source_raw = instrument.get("electron_source") if instrument else None

    voltage = instrument.get("voltage") if instrument else None
    # mmCIF `_em_imaging.accelerating_voltage` is typed int (kilovolts);
    # CETS `Instrument.voltage` is a float.
    accelerating_voltage = round(voltage) if voltage is not None else None

    return EmImaging(
        entry_id=dataset_name,
        id=region_index,
        microscope_model=instrument.get("microscope_model") if instrument else None,
        mode="BRIGHT FIELD",
        illumination_mode="FLOOD BEAM",  # Standard for cryo-ET; SPOT SCAN only for STEM
        specimen_id="1",  # to em_specimen.id — hardcoded key placeholder
        tilt_angle_min=tilt_angle_min,
        tilt_angle_max=tilt_angle_max,
        accelerating_voltage=accelerating_voltage,
        electron_source=ELECTRON_SOURCE_TO_MMCIF.get(electron_source_raw) if electron_source_raw else None,
        nominal_cs=acquisition_session.get("spherical_aberration") if acquisition_session else None,
    )
