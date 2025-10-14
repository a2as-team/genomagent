from typing import Literal

from pydantic import BaseModel


class DetectionOutput(BaseModel):
    detected_task: Literal[
        "Gene Alias",
        "Gene disease association",
        "Gene location",
        "Gene SNP association",
        "Gene name conversion",
        "Protein-coding genes",
        "DNA to human genome",
        "DNA to multiple species",
        "SNP location"
    ]

    term: str

class FieldPaths(BaseModel):
    field_paths: list[str]