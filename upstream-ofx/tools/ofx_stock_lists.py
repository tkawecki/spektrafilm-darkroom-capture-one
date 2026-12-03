"""Shared OFX stock ordering for the self-contained native plugin build."""

from __future__ import annotations

from pathlib import Path


DEFAULT_FILM_STOCK = "kodak_portra_400"
DEFAULT_PAPER_STOCK = "kodak_portra_endura"

_LEGACY_FILM_ORDER = (
    "kodak_ektar_100",
    "kodak_portra_160",
    "kodak_portra_400",
    "kodak_portra_800",
    "kodak_portra_800_push1",
    "kodak_portra_800_push2",
    "kodak_gold_200",
    "kodak_ultramax_400",
    "kodak_vision3_50d",
    "kodak_vision3_250d",
    "kodak_verita_200d",
    "kodak_vision3_200t",
    "kodak_vision3_500t",
    "fujifilm_pro_400h",
    "fujifilm_c200",
    "fujifilm_xtra_400",
    "kodak_ektachrome_100",
    "kodak_kodachrome_64",
    "fujifilm_velvia_100",
    "fujifilm_provia_100f",
)

_LEGACY_PAPER_ORDER = (
    "kodak_endura_premier",
    "kodak_ultra_endura",
    "kodak_ektacolor_edge",
    "kodak_supra_endura",
    "kodak_portra_endura",
    "fujifilm_crystal_archive_typeii",
    "kodak_2383",
    "kodak_2393",
)


# Six colour films added later (see THIRD-PARTY.md). Append only: historical stock
# indices and sampled profile data remain unchanged for saved looks.
_ADDED_COLOR_FILMS = (
    "fujifilm_eterna_250d",
    "fujifilm_velvia_100f",
    "kodak_ultramax_800",
    "kodak_vision2_100t",
    "kodak_vision2_500t",
    "kodak_vision2_50d",
)

# Community stocks (Spektrafilm C1, 2026-12-03; user decision, an exception to "profiles only from Python main"):
# colour films and colour print films of the Negs project (noahhaasis/negs, data/profiles; profiles CC BY-SA 4.0,
# partly adapted from Fotufilm by MUAStudio Inc., partly prepared from manufacturer datasheets). Read from
# upstream-ofx/Resources/data-community/profiles (source commit and licences: SOURCE.md there). Append only, after
# every other stock: the indices of all earlier stocks, and therefore saved looks and generated data, stay unchanged.
COMMUNITY_FILMS = (
    "agfa_agfachrome_50",
    "agfa_agfachrome_100",
    "agfa_agfachrome_200",
    "agfa_portrait_xps_160",
    "cinestill_400d",
    "cinestill_800t",
    "fotufilm_infrared_color",
    "fujifilm_64t_type_ii",
    "fujifilm_astia_100f",
    "fujifilm_eterna_250",
    "fujifilm_eterna_400",
    "fujifilm_eterna_500",
    "fujifilm_eterna_vivid_160",
    "fujifilm_eterna_vivid_250d",
    "fujifilm_eterna_vivid_500",
    "fujifilm_f64d",
    "fujifilm_pro_160c",
    "fujifilm_pro_160ns",
    "fujifilm_pro_160s",
    "fujifilm_pro_800z",
    "fujifilm_provia_400f",
    "fujifilm_provia_400x",
    "fujifilm_reala_500d",
    "fujifilm_reala_ace",
    "fujifilm_sensia_100",
    "fujifilm_sensia_200",
    "fujifilm_sensia_400",
    "fujifilm_superia_200",
    "fujifilm_superia_1600",
    "fujifilm_reala_100",
    "fujifilm_true_definition_400",
    "fujifilm_velvia_50",
    "harman_phoenix_200",
    "kodak_aerochrome_1443",
    "kodak_aerocolor_2460",
    "kodak_exr_100t",
    "kodak_kodachrome_25",
    "kodak_kodachrome_200",
    "kodak_kodacolor_100",
    "kodak_portra_400nc",
    "kodak_portra_400vc",
    "konica_professional_160",
    "lomography_color_100",
    "lomography_lomochrome_metropolis",
    "lomography_lomochrome_turquoise",
)
COMMUNITY_PAPERS = (
    "agfa_print_cp30",
    "fujifilm_eterna_cp_3513di",
    "fujifilm_eterna_cp_3514di",
    "fujifilm_eterna_cp_3521xd",
    "fujifilm_eterna_cp_3523xd",
)
COMMUNITY_STOCKS = frozenset((*COMMUNITY_FILMS, *COMMUNITY_PAPERS))
COMMUNITY_DATA_DIR = Path(__file__).resolve().parents[1] / "Resources" / "data-community"
COMMUNITY_PROFILE_DIR = COMMUNITY_DATA_DIR / "profiles"


def is_community(stock: str) -> bool:
    return stock in COMMUNITY_STOCKS


def community_profile_path(stock: str) -> Path:
    if not is_community(stock):
        raise KeyError(f"{stock} is not a community stock")
    return COMMUNITY_PROFILE_DIR / f"{stock}.json"


FILMS = [*_LEGACY_FILM_ORDER, *_ADDED_COLOR_FILMS, *COMMUNITY_FILMS]
PAPERS = [*_LEGACY_PAPER_ORDER, *COMMUNITY_PAPERS]
DEFAULT_FILM_INDEX = FILMS.index(DEFAULT_FILM_STOCK)
DEFAULT_PAPER_INDEX = PAPERS.index(DEFAULT_PAPER_STOCK)


__all__ = [
    "COMMUNITY_DATA_DIR",
    "COMMUNITY_FILMS",
    "COMMUNITY_PAPERS",
    "COMMUNITY_PROFILE_DIR",
    "COMMUNITY_STOCKS",
    "DEFAULT_FILM_INDEX",
    "DEFAULT_FILM_STOCK",
    "DEFAULT_PAPER_INDEX",
    "DEFAULT_PAPER_STOCK",
    "FILMS",
    "PAPERS",
    "community_profile_path",
    "is_community",
]
