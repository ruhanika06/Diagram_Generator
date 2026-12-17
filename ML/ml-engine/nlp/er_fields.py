"""Extract field lists from explicit entity descriptions."""

import re

from pydantic import BaseModel


class EntityField(BaseModel):
    name: str
    primary_key: bool = False
    primary_key_inferred: bool = False
    foreign_key: bool = False
    unique: bool = False
    nullable: bool | None = None
    data_type: str | None = None


def extract_fields(text: str, entity: str) -> list[EntityField]:
    name = re.escape(entity.strip())
    pattern = rf"\b{name}s?\s+(?:has|have|contains|includes|stores|with)\s+(?:attributes?\s*:?\s+)?([^.;]+)"
    fields = {}
    for match in re.finditer(pattern, text, re.IGNORECASE):
        for item in re.split(r",\s*(?:and\s+)?|\s+and\s+", match[1]):
            item = re.sub(r"^(?:a|an|the)\s+", "", item.strip(), flags=re.I)
            unique = bool(re.search(r"\bunique\b", item, re.I))
            primary = bool(re.search(r"\bprimary key\b|\(PK\)", item, re.I))
            foreign = bool(re.search(r"\bforeign key\b|\(FK\)", item, re.I))
            optional = bool(re.search(r"\b(?:optional|nullable)\b", item, re.I))
            mandatory = bool(re.search(r"\b(?:required|mandatory|not null)\b", item, re.I))
            field_name = re.sub(
                r"\b(?:unique|primary key|foreign key|optional|nullable|required|mandatory|not null)\b|\((?:PK|FK)\)",
                "", item, flags=re.I,
            ).strip()
            if not re.fullmatch(r"[\w]+(?:[ -][\w]+){0,4}", field_name):
                continue
            key = re.sub(r"[ -]+", "_", field_name.lower())
            inferred_key = unique and key == re.sub(r"\s+", "_", entity.lower()) + "_id" and not primary
            fields[key] = EntityField(
                name=key, primary_key=primary or inferred_key, primary_key_inferred=inferred_key,
                foreign_key=foreign, unique=unique,
                nullable=False if primary or inferred_key or mandatory else True if optional else None,
            )
    return list(fields.values())
