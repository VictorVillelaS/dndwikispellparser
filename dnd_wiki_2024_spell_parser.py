from collections import defaultdict

import requests as r
from bs4 import BeautifulSoup
from functools import lru_cache
import pandas as pd
from dataclasses import dataclass
from tabulate import tabulate
from pathlib import Path


@dataclass
class Spell:
    name: str
    url: str
    classes: list[str]
    school: str
    level: int
    special: str

# Request para ver todas as magias presentes
ALL_SPELLS_URL = "https://dnd2024.wikidot.com/spell:all"
OUTPUT_PATH = Path(__file__).parent / "output"
SPELL_TABLES_FOLDER = ""

@lru_cache(maxsize=1)
def get_all_spells() -> dict[str, list[Spell]]:
    response = r.get(ALL_SPELLS_URL)

    if response.status_code != 200:
        raise Exception(f"Erro: Request com código {response.status_code}")

    # Tabela com todos os feitiços está na tag <table class="wiki-content-table">
    # Tem nove sub-tabelas com os feitiços de cada círculo,
    # cada um na tag <div id="wiki-tab-0-0">, <div id="wiki-tab-0-1"> até <div id="wiki-tab-0-9">

    table_div_ids = {
        0: "wiki-tab-0-0",
        1: "wiki-tab-0-1",
        2: "wiki-tab-0-2",
        3: "wiki-tab-0-3",
        4: "wiki-tab-0-4",
        5: "wiki-tab-0-5",
        6: "wiki-tab-0-6",
        7: "wiki-tab-0-7",
        8: "wiki-tab-0-8",
        9: "wiki-tab-0-9"
    }

    soup = BeautifulSoup(response.content, "html.parser")

    spells_dict = {}
    for spell_level, div_id in table_div_ids.items():

        level_spells = []
        table = soup.find("div", {"id": div_id})

        if not table:
            print(f"Erro: Tabela de feitiços {spell_level} não encontrada")
            continue

        rows = table.find_all("tr")
        for row in rows:
            try:
                # Desconsidera headers
                if row.find("th") is not None:
                    continue

                # Colunas hardcoded da wiki
                name_url, school, classes, cast_time, range, components, duration = row.find_all("td")

                # Limpa dados e monta dataclass
                name, url = name_url.text.strip(), name_url.find("a").get("href")
                classes = classes.text.split(",")
                classes = [character_class.strip() for character_class in classes]

                # Pega parâmetros especiais
                special = []
                if duration.find("sup", string="C"):  # Concentracao
                    special.append("C")
                if cast_time.find("sup", string="R"):  # Ritual
                    special.append("R")
                if "(C*)" in components.text or "(C)" in components.text:
                    special.append("M")
                special = ", ".join(special) if special else "-"

                spell = Spell(
                    name=name,
                    url=str(url),
                    school=school.text,
                    classes=classes,
                    level=spell_level,
                    special=special,)

                level_spells.append(spell)

            except Exception as e:
                print(f"Erro ocorreu na linha {row.text}, tabela {div_id}: {e}")
                continue

        spells_dict[spell_level] = level_spells

    return spells_dict


def generate_markdown_class_spell_tables(header_indentation:int=3):
    """
    Gera arquivos Markdown com feitiços para todas as classes

    :param header_indentation: número de # nos headers das tabelas
    :return:
    """
    # Pega todos os feitiços, e separa em class_spell_dict por classe e nível
    # {class: {nivel: [spells na classe e nivel]}}
    spells_dict = get_all_spells()
    class_spell_dict = defaultdict(lambda: defaultdict(list))

    spells_list = [spell for level in spells_dict.values() for spell in level]
    # Itera sobre todos os feitiços
    for spell in spells_list:
        classes = spell.classes
        level = spell.level

        for char_class in classes:  # Adiciona o feitiço na classe apropriada e no nível apropriado
            class_spell_dict[char_class][level].append(spell)

    # Para cada classe, gera um documento markdown estruturando as tabelas
    table_headers = ["Spell", "School", "Special"]
    for char_class in class_spell_dict.keys():
        char_table_text = ""
        char_spells = class_spell_dict[char_class]

        # Adiciona texto das tabelas
        for level in char_spells.keys():
            char_table_text += f"{"#"*header_indentation} Level {level} {char_class} Spells\n"
            spell_level_data = [[spell.name, spell.school, spell.special] for spell in char_spells[level]]
            char_table_text += f"{tabulate(spell_level_data, table_headers, tablefmt="github")}\n\n"

        # Salva arquivo na pasta
        Path(OUTPUT_PATH / SPELL_TABLES_FOLDER).mkdir(parents=True, exist_ok=True) # Cria a pasta
        with open(OUTPUT_PATH / SPELL_TABLES_FOLDER / f"{char_class}_spells.md", "w") as file:
            file.write(char_table_text)




generate_markdown_class_spell_tables()


