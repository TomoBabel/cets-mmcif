from typing import Dict, Any, List, Optional
from cets_mmcif.models.categories import EmImageRecording


def _average_dose_per_image(images: List[Dict[str, Any]]) -> Optional[float]:
    """
    Average per-image electron dose increment, derived from the
    (monotonically increasing) TiltImage.accumulated_dose values.

    The images list is ordered by section/tilt angle, not necessarily by
    acquisition time (e.g. dose-symmetric tilt schemes), so this sorts by
    acquisition_order first when every image in the series has one.
    """
    if images and all(img.get("acquisition_order") is not None for img in images):
        ordered = sorted(images, key=lambda img: img["acquisition_order"])
    else:
        ordered = images

    doses = [
        img["accumulated_dose"] for img in ordered
        if img.get("accumulated_dose") is not None
    ]
    if len(doses) < 2:
        return None

    increments = [doses[i + 1] - doses[i] for i in range(len(doses) - 1)]
    return sum(increments) / len(increments)


def extract_em_image_recording(
    region: Dict[str, Any],
    region_index: int,
    instrument: Optional[Dict[str, Any]] = None,
) -> EmImageRecording:
    """
    Args:
        region: CETS region dictionary
        region_index: Index of the region (1-based)
        instrument: The CETS Instrument used for this region's tilt series
            (resolved via TiltSeries.acquisition_session_id -> AcquisitionSession
            -> Instrument), or None if it could not be resolved.
    """
    tilt_series_list = region.get("tilt_series", [])
    num_real_images = None
    average_exposure_time = None
    avg_electron_dose_per_image = None
    if tilt_series_list:
        images = tilt_series_list[0].get("images", [])
        num_real_images = len(images) if images else None

        exposure_times = [
            img.get("exposure_time")
            for img in images
            if img.get("exposure_time") is not None
        ]
        if exposure_times:
            average_exposure_time = sum(exposure_times) / len(exposure_times)

        avg_electron_dose_per_image = _average_dose_per_image(images)

    return EmImageRecording(
        id=region_index,
        imaging_id=region_index,
        num_real_images=num_real_images,
        detector_mode=None,
        film_or_detector_model=instrument.get("detector_model") if instrument else None,
        average_exposure_time=average_exposure_time,
        avg_electron_dose_per_image=avg_electron_dose_per_image,
    )
