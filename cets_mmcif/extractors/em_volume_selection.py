from typing import Dict, Any, List, Optional
from cets_mmcif.models.categories import EmVolumeSelection

# CETS Annotation types that represent individual picked-point coordinates
# (particle/subvolume centres), as opposed to masks, probability maps, or
# extended-geometry annotations (spheres, meshes, etc.).
POINT_ANNOTATION_TYPES = {
    "point_set_2D",
    "point_set_3D",
    "point_vector_set_2D",
    "point_vector_set_3D",
    "point_matrix_set_2D",
    "point_matrix_set_3D",
}


def _count_picked_points(annotations: List[Dict[str, Any]]) -> Optional[int]:
    """
    CETS has no direct 'number of subtomograms extracted' field, so this
    is approximated by counting coordinates across the region's point-type
    annotations.
    """
    point_annotations = [
        ann for ann in annotations
        if ann.get("annotation_type") in POINT_ANNOTATION_TYPES
    ]
    if not point_annotations:
        return None

    return sum(
        len(ann.get("origin2D") or ann.get("origin3D") or [])
        for ann in point_annotations
    )


def extract_em_volume_selection(
    region: Dict[str, Any],
    region_index: int
) -> Optional[EmVolumeSelection]:
    """
    Extract em_volume_selection data from a CETS region.

    Returns None unless both num_tomograms and num_volumes_extracted can be
    derived — both are mandatory mmCIF items for this category, and there's
    nothing meaningful to emit before a region has been picked.
    """
    tomograms = region.get("tomograms", [])
    num_tomograms = len(tomograms) if tomograms else None

    num_volumes_extracted = _count_picked_points(region.get("annotations") or [])

    if num_tomograms is None or num_volumes_extracted is None:
        return None

    return EmVolumeSelection(
        id=region_index,
        image_processing_id=region_index,
        num_tomograms=num_tomograms,
        method=None,
        num_volumes_extracted=num_volumes_extracted,
        reference_model=None,
        details=None
    )
