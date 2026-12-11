import gemmi
import json
import logging
from pathlib import Path

from cets_mmcif.extractors import (
    extract_em_experiment,
    extract_em_imaging,
    extract_em_tomography,
    extract_em_imaging_optics,
    extract_em_tomography_specimen,
    extract_em_image_recording,
    extract_em_image_processing,
    extract_em_volume_selection,
    extract_em_final_classification,
    extract_em_single_particle_entity,
    extract_em_image_scans,
    extract_em_3d_reconstruction,
    extract_em_software,
    extract_em_specimen,
    extract_em_map,
    extract_em_3d_fitting,
    extract_em_3d_fitting_list,
)
from cets_mmcif.serialisers.mmcif_serialiser import serialize_category
from cets_mmcif.utilities import add_category_separators

logger = logging.getLogger(__name__)


def _resolve_instrument_and_session(
    region: dict,
    acquisition_sessions_by_id: dict,
    instruments_by_id: dict,
):
    """
    Resolve the Instrument and AcquisitionSession used for a region's
    (first) tilt series, via TiltSeries.acquisition_session_id ->
    AcquisitionSession.instrument_id -> Instrument.

    Returns (instrument, acquisition_session), either of which may be None
    if the region has no tilt series or the reference can't be resolved.
    """
    tilt_series_list = region.get("tilt_series", [])
    if not tilt_series_list:
        return None, None

    session_id = tilt_series_list[0].get("acquisition_session_id")
    acquisition_session = (
        acquisition_sessions_by_id.get(session_id) if session_id else None
    )

    instrument = None
    if acquisition_session:
        instrument_id = acquisition_session.get("instrument_id")
        if instrument_id:
            instrument = instruments_by_id.get(instrument_id)

    return instrument, acquisition_session


def convert_cets_to_mmcif(
    cets_input_path: Path,
    mmcif_output_path: Path
):
    """Convert CETS JSON to mmCIF using extractors and serializers."""

    with open(cets_input_path, "r") as f:
        cets_data = json.load(f)

    dataset_name = cets_data.get("name", "unknown")
    regions = cets_data.get("regions", [])

    instruments_by_id = {
        instrument["id"]: instrument
        for instrument in cets_data.get("instruments", [])
        if instrument.get("id") is not None
    }
    acquisition_sessions_by_id = {
        session["id"]: session
        for session in cets_data.get("acquisition_sessions", [])
        if session.get("id") is not None
    }

    doc = gemmi.cif.Document()
    block = doc.add_new_block(dataset_name)

    block.set_pair("_entry.id", dataset_name)
    block.set_pair("_audit_conform.dict_name", "mmcif_pdbx.dic")
    block.set_pair("_audit_conform.dict_version", "5.409")
    block.set_pair("_audit_conform.dict_location",
                   "http://mmcif.pdb.org/dictionaries/ascii/mmcif_pdbx.dic")

    experiments = []
    imaging_data = []
    tomography_data = []
    optics_data = []
    specimen_data = []
    tomo_specimen_data = []
    recording_data = []
    processing_data = []
    volume_selection_data = []
    final_classification_data = []
    single_particle_entity_data = []
    image_scans_data = []
    reconstruction_data = []
    software_data = []
    map_data = []
    fitting_data = []
    fitting_list_data = []

    for region_index, region in enumerate(regions, start=1):
        experiments.append(extract_em_experiment(dataset_name, region_index))

        specimen_data.append(extract_em_specimen(region_index))

        instrument, acquisition_session = _resolve_instrument_and_session(
            region, acquisition_sessions_by_id, instruments_by_id
        )

        imaging = extract_em_imaging(
            region, dataset_name, region_index,
            instrument=instrument, acquisition_session=acquisition_session,
        )
        if imaging:
            imaging_data.append(imaging)

        tomography = extract_em_tomography(region, region_index)
        if tomography:
            tomography_data.append(tomography)

        optics_data.append(extract_em_imaging_optics(region, region_index))
        tomo_specimen_data.append(extract_em_tomography_specimen(region_index))
        recording_data.append(
            extract_em_image_recording(region, region_index, instrument=instrument)
        )
        processing_data.append(extract_em_image_processing(region, region_index))

        volume_selection = extract_em_volume_selection(region, region_index)
        if volume_selection:
            volume_selection_data.append(volume_selection)

        final_classification_data.append(
            extract_em_final_classification(region, region_index)
        )
        single_particle_entity_data.append(
            extract_em_single_particle_entity(region, dataset_name, region_index)
        )
        image_scans_data.append(
            extract_em_image_scans(region, dataset_name, region_index)
        )

        reconstruction = extract_em_3d_reconstruction(region, dataset_name, region_index)
        if reconstruction:
            reconstruction_data.append(reconstruction)

        software_data.append(extract_em_software(region, region_index))

        map_item = extract_em_map(region, dataset_name, region_index)
        if map_item:
            map_data.append(map_item)

        fitting = extract_em_3d_fitting(region, dataset_name, region_index)
        if fitting:
            fitting_data.append(fitting)

        fitting_list_data.extend(extract_em_3d_fitting_list(region, region_index))

    serialize_category(block, experiments)
    serialize_category(block, imaging_data)
    serialize_category(block, tomography_data)
    serialize_category(block, optics_data)
    serialize_category(block, specimen_data)
    serialize_category(block, tomo_specimen_data)
    serialize_category(block, recording_data)
    serialize_category(block, processing_data)
    serialize_category(block, volume_selection_data)
    serialize_category(block, final_classification_data)
    serialize_category(block, single_particle_entity_data)
    serialize_category(block, image_scans_data)
    serialize_category(block, reconstruction_data)
    serialize_category(block, software_data)
    serialize_category(block, map_data)
    serialize_category(block, fitting_data)
    serialize_category(block, fitting_list_data)

    mmcif_string = doc.as_string()
    mmcif_string = add_category_separators(mmcif_string)

    mmcif_output_path.mkdir(parents=True, exist_ok=True)
    mmcif_output_file = mmcif_output_path / f"{dataset_name}.cif"
    with open(mmcif_output_file, "w") as f:
        f.write(mmcif_string + "\n")

    logger.info(f"Written mmCIF file: {mmcif_output_file}")
