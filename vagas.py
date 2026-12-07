
import asyncio
import logging
import math
import re
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord.ext import commands


# ==========================================
# DC REBIRTH - CENTRAL DE ORIGENS
# VERSÃO COM SINCRONIZAÇÃO AUTOMÁTICA
# ==========================================

logger = logging.getLogger("dc_rebirth.vagas")

BASE = Path(__file__).resolve().parent
BANCO = BASE / "vagas.db"

CARGO_REGISTRADORES = 1536539488510148642
CARGO_NAO_REGISTRADO = 1528788681970810952
CANAL_LOGS = 1534717254980079797

POR_PAGINA = 8

COR_PRINCIPAL = discord.Color.from_rgb(78, 91, 160)
COR_SUCESSO = discord.Color.from_rgb(67, 156, 105)
COR_ERRO = discord.Color.from_rgb(200, 65, 80)
COR_AVISO = discord.Color.from_rgb(210, 156, 75)


# ==========================================
# CONFIGURAÇÃO VISUAL DOS NÚCLEOS
# ==========================================

EMOJIS = {
    "Biônico": "🤖",
    "Cósmico": "🌌",
    "Místico": "🔮",
    "Mitológico": "⚡",
    "Humano": "🦇",
    "Metahumanos": "🧬",
    "Lanternas": "💚",
    "Civis": "🏙️",
    "Vips": "👑",
}

CORES = {
    "Biônico": discord.Color.from_rgb(70, 145, 195),
    "Cósmico": discord.Color.from_rgb(115, 90, 190),
    "Místico": discord.Color.from_rgb(155, 90, 180),
    "Mitológico": discord.Color.from_rgb(210, 160, 70),
    "Humano": discord.Color.from_rgb(75, 105, 175),
    "Metahumanos": discord.Color.from_rgb(50, 180, 140),
    "Lanternas": discord.Color.from_rgb(50, 175, 85),
    "Civis": discord.Color.from_rgb(120, 145, 165),
    "Vips": discord.Color.from_rgb(210, 170, 65),
}


# ==========================================
# CATÁLOGO COMPLETO DE ORIGENS
#
# Para remover uma origem, retire seu nome
# desta lista ou coloque # antes da linha.
#
# Também é possível usar "~~Nome~~" para
# arquivar temporariamente uma origem.
#
# Reinicie o bot após alterar o catálogo.
# ==========================================

NUCLEOS = {
    "Biônico": [
        "Stone",
        "Corben",
        "Graves",
        "Tornado Vermelho",
        "GI Robot",
        "Steele",
        "Cérebro",
        "Amazo",
        "Kapatelis",
        "Brainiac 8",
    ],

    "Cósmico": [
        "J'onzz",
        "M'orzz",
        "Alefa'ak",
        "Zod",
        "Hul-Ul",
        "El",
        "Zor-El",
        "Kon-El",
        "Koriand'R",
        "Komand'R",
        "Ione",
        "Dox",
        "Dox II",
        "Strange",
        "Lewis",
        "Thal",
        "Hol",
        "Blake",
        "L-Ron",
        "Lil'l",
        "Maxima",
        "Freeman",
        "MDCCXCI",
    ],

    "Místico": [
        "Zatara",
        "John",
        "Constantine",
        "Blood",
        "Nelson",
        "Nassour",
        "Inwudu",
        "Thirteen",
        "Roth",
        "Brand",
        "Holland",
        "Moone",
        "Chimpanzee",
        "Cassidy",
        "Bennett",
        "Winston",
        "Colchis",
        "Wotan",
        "Faust",
        "Bleak",
        "Craddock",
    ],

    "Mitológico": [
        "Prince",
        "Troy",
        "Sandsmark",
        "Grace",
        "Flor",
        "Minerva",
        "Curry",
        "Nereus",
        "Marius",
        "Tula",
        "Thar",
        "Hyde",
        "Batson",
        "Blomfield",
        "Teth",
        "Tomaz",
        "Hall",
        "Saunders",
        "Zahavah",
        "Antíope",
        "Hipólita",
        "Dolphin",
        "Hila",
        "Marquez",
        "Tomaz (Amon)",
    ],

    "Humano": [
        "Wayne",
        "Grayson",
        "Todd",
        "Drake",
        "Al Ghul Wayne",
        "Fox",
        "Valley",
        "Brown",
        "Kane",
        "Cain",
        "Gordon",
        "Bertinelli",
        "Khan",
        "Wu-San",
        "Al Ghul (Talia)",
        "Al Ghul (Ra's)",
        "Kyle",
        "Quinzel",
        "Napier",
        "Nygma",
        "Dorrance",
        "Dent",
        "Cobblepot",
        "Crane",
        "Sionis",
        "Elliot",
        "Desmond",
        "Valentin",
        "Langstrom",
        "Queen",
        "Hawke",
        "Harper",
        "Dearden",
        "King-Jones",
        "Merlyn",
        "Crock",
        "Nguyen",
        "Onomatopeia",
        "Zytle",
        "Zinda",
        "Luthor",
        "Schott",
        "Irons",
        "Hammond",
        "Hand",
        "Hyde",
        "Snart",
        "Rory",
        "Scudder",
        "Harkness",
        "Jesse",
        "Kadabra",
        "Lawton",
        "Smith",
        "Toro",
        "Waller",
        "Trevor",
        "Scott",
        "Hayden",
        "Kord",
        "Reyes",
        "Grant",
        "Whitmore",
        "Tyler",
        "Sage",
        "McCabe",
        "Palmer",
        "Holt",
        "Carter",
        "Ervin",
        "Beecher",
        "Hank",
        "Granger",
        "Adam",
        "Zmeck",
    ],

    "Metahumanos": [
        "Isley",
        "Karlo",
        "Jones",
        "Fries",
        "Thomas",
        "Lance",
        "Da Costa",
        "Olafsdotter",
        "Raymond",
        "Hunkel",
        "Rothstein",
        "Nanaue",
        "Grodd",
        "Zuel",
        "Rudy",
        "Michaels",
        "Allen",
        "West",
        "Garrick",
        "Allen II",
        "Mercury",
        "Chambers",
        "Thawne",
        "Zolomon",
        "Heart",
        "O'Brian",
        "Dibny",
        "Light",
        "Mason",
        "Markov",
        "Willis",
        "Jinx",
        "William",
        "Pierce",
        "Baker",
        "Hoshi",
        "Logan",
        "Snow",
        "Hawkins",
        "Emerson",
        "Worth",
        "Wilson",
        "Flinders",
        "Hayden",
        "Rathaway",
        "Snart",
    ],

    "Lanternas": [
        "Jordan",
        "Stewart",
        "Gardner",
        "Rayner",
        "Cruz",
        "Baz",
        "Thal",
        "Ferris",
        "Atrocitus",
        "Vix",
        "Rrab",
        "Natu",
        "Tomar",
        "Omoto",
        "Ch'p",
        "Stel",
        "Iolande",
        "Cynril",
        "Riam",
        "Nol-Anj",
        "Bleez",
        "Starr",
        "Skallox",
        "Moore",
        "Bro'Dee",
        "Warth",
        "Iroque",
        "Larfreeze",
        "Arkillo",
        "Drak",
        "Kryb",
        "Sil",
        "Sur",
        "Bedovian",
    ],

    "Civis": [
        "Lane",
        "Olsen",
        "White",
        "Kent",
        "Pearlman",
        "Bennett",
        "Fox",
        "Gordon",
        "Bullock",
        "Sawyer",
        "Montoya",
        "Vale",
        "Pennyworth",
        "Falcone",
        "Maroni",
        "Zucco",
        "Strange",
        "Smoak",
        "West",
        "Stein",
        "Stone",
        "Cale",
    ],

    "Vips": [
        "Trainor",
        "Farr",
        "Caulder",
        "Krinn",
        "Ardeen",
        "Ranzz",
        "Wazzo",
        "Lorn",
        "Gand",
        "Zor-L",
    ],
}


# ==========================================
# ORIGENS COM VAGAS ESPECIAIS
# ==========================================

LIMITES_ESPECIAIS = {
    ("Metahumanos", "Markov"): 2,
    ("Metahumanos", "Flinders"): 2,
}


def limite_da_origem(nucleo, nome):
    return LIMITES_ESPECIAIS.get(
        (nucleo, nome),
        1,
    )


# ==========================================
# VALIDAÇÃO DO CATÁLOGO
# ==========================================

def catalogo_atual():
    catalogo = {}

    for nucleo, nomes in NUCLEOS.items():
        encontrados = set()

        for nome_original in nomes:
            nome = nome_original.strip()

            if not nome:
                continue

            # Ignora nomes riscados.
            if nome.startswith("~~") and nome.endswith("~~"):
                continue

            chave = nome.casefold()

            # Evita duplicatas no mesmo núcleo.
            if chave in encontrados:
                logger.warning(
                    "Origem duplicada ignorada: %s | %s",
                    nome,
                    nucleo,
                )
                continue

            encontrados.add(chave)

            catalogo[(nucleo, nome)] = limite_da_origem(
                nucleo,
                nome,
            )

    return catalogo


# ==========================================
# PERMISSÕES
# ==========================================

def eh_admin(ctx):
    if ctx.guild is None:
        return False

    permissoes = ctx.author.guild_permissions

    return (
        permissoes.administrator
        or permissoes.manage_guild
    )


def eh_registrador(ctx):
    if ctx.guild is None:
        return False

    return any(
        cargo.id == CARGO_REGISTRADORES
        for cargo in getattr(ctx.author, "roles", [])
    )


def permissao_registrador():
    async def verificar(ctx):
        return eh_admin(ctx) or eh_registrador(ctx)

    return commands.check(verificar)


def permissao_admin():
    async def verificar(ctx):
        return eh_admin(ctx)

    return commands.check(verificar)


# ==========================================
# BANCO DE DADOS
# ==========================================

@contextmanager
def conectar():
    db = sqlite3.connect(
        BANCO,
        timeout=20,
    )

    db.row_factory = sqlite3.Row

    try:
        db.execute("PRAGMA busy_timeout = 20000")
        db.execute("PRAGMA foreign_keys = ON")

        with db:
            yield db

    finally:
        db.close()


def iniciar_banco():
    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")

        db.execute("""
            CREATE TABLE IF NOT EXISTS origens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nucleo TEXT NOT NULL,
                nome TEXT NOT NULL,
                limite INTEGER NOT NULL DEFAULT 1,
                ocupadas INTEGER NOT NULL DEFAULT 0,
                bloqueada INTEGER NOT NULL DEFAULT 0,
                ativa INTEGER NOT NULL DEFAULT 1,
                UNIQUE(nucleo, nome)
            )
        """)

        # Migração automática do banco antigo.
        colunas = {
            coluna["name"]
            for coluna in db.execute(
                "PRAGMA table_info(origens)"
            ).fetchall()
        }

        if "ativa" not in colunas:
            db.execute("""
                ALTER TABLE origens
                ADD COLUMN ativa INTEGER
                NOT NULL DEFAULT 1
            """)

            logger.info(
                "Banco migrado: coluna ativa adicionada."
            )

        db.execute("""
            CREATE TABLE IF NOT EXISTS registros (
                guild_id INTEGER NOT NULL,
                usuario_id INTEGER NOT NULL,
                origem_id INTEGER NOT NULL,
                registrado_em TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (guild_id, usuario_id),
                FOREIGN KEY (origem_id)
                    REFERENCES origens(id)
            )
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_registros_origem
            ON registros(origem_id)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_origens_ativas
            ON origens(ativa, nucleo, nome)
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS historico_vagas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                acao TEXT NOT NULL,
                origem TEXT,
                nucleo TEXT,
                usuario_id INTEGER,
                responsavel_id INTEGER,
                motivo TEXT,
                criado_em TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,
                enviado INTEGER NOT NULL DEFAULT 0
            )
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_historico_vagas_guild
            ON historico_vagas(guild_id, id)
        """)

        resumo = sincronizar_catalogo(db)

    return resumo


# ==========================================
# SINCRONIZAÇÃO AUTOMÁTICA DO CATÁLOGO
# ==========================================

def sincronizar_catalogo(db):
    catalogo = catalogo_atual()

    if not catalogo:
        raise RuntimeError(
            "O catálogo de origens está vazio. "
            "Sincronização cancelada por segurança."
        )

    existentes = db.execute("""
        SELECT *
        FROM origens
    """).fetchall()

    mapa_existentes = {
        (origem["nucleo"], origem["nome"]): origem
        for origem in existentes
    }

    novas = 0
    arquivadas = 0
    reativadas = 0

    # Arquiva origens que não estão mais no código.
    # Nenhum registro ou histórico é apagado.
    for chave, origem in mapa_existentes.items():
        if chave not in catalogo and origem["ativa"]:
            db.execute("""
                UPDATE origens
                SET ativa = 0
                WHERE id = ?
            """, (origem["id"],))

            arquivadas += 1

            logger.info(
                "Origem arquivada: %s | %s",
                origem["nome"],
                origem["nucleo"],
            )

    # Cadastra novas origens e reativa as antigas.
    for (nucleo, nome), limite in catalogo.items():
        anterior = mapa_existentes.get(
            (nucleo, nome)
        )

        if anterior is None:
            db.execute("""
                INSERT INTO origens (
                    nucleo,
                    nome,
                    limite,
                    ocupadas,
                    bloqueada,
                    ativa
                )
                VALUES (?, ?, ?, 0, 0, 1)
            """, (
                nucleo,
                nome,
                limite,
            ))

            novas += 1

        else:
            if not anterior["ativa"]:
                reativadas += 1

            # Preserva ocupações e bloqueios.
            db.execute("""
                UPDATE origens
                SET limite = ?,
                    ativa = 1
                WHERE id = ?
            """, (
                limite,
                anterior["id"],
            ))

    # Corrige apenas ocupações inferiores ao
    # número de registros vinculados.
    # Ocupações manuais antigas são preservadas.
    db.execute("""
        UPDATE origens
        SET ocupadas = MAX(
            ocupadas,
            (
                SELECT COUNT(*)
                FROM registros
                WHERE registros.origem_id = origens.id
            )
        )
    """)

    total_ativas = db.execute("""
        SELECT COUNT(*) AS total
        FROM origens
        WHERE ativa = 1
    """).fetchone()["total"]

    total_arquivadas = db.execute("""
        SELECT COUNT(*) AS total
        FROM origens
        WHERE ativa = 0
    """).fetchone()["total"]

    return {
        "novas": novas,
        "arquivadas": arquivadas,
        "reativadas": reativadas,
        "ativas": total_ativas,
        "total_arquivadas": total_arquivadas,
    }


# ==========================================
# HISTÓRICO
# ==========================================

def salvar_historico(
    db,
    guild_id,
    acao,
    origem=None,
    nucleo=None,
    usuario_id=None,
    responsavel_id=None,
    motivo=None,
):
    cursor = db.execute("""
        INSERT INTO historico_vagas (
            guild_id,
            acao,
            origem,
            nucleo,
            usuario_id,
            responsavel_id,
            motivo
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        guild_id,
        acao,
        origem,
        nucleo,
        usuario_id,
        responsavel_id,
        motivo,
    ))

    return cursor.lastrowid


def consultar_historico(guild_id, limite=10):
    with conectar() as db:
        return db.execute("""
            SELECT *
            FROM historico_vagas
            WHERE guild_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (
            guild_id,
            limite,
        )).fetchall()


def historico_pendente(guild_id, limite=25):
    with conectar() as db:
        return db.execute("""
            SELECT *
            FROM historico_vagas
            WHERE guild_id = ?
              AND enviado = 0
            ORDER BY id ASC
            LIMIT ?
        """, (
            guild_id,
            limite,
        )).fetchall()


def marcar_historico_enviado(historico_id):
    with conectar() as db:
        db.execute("""
            UPDATE historico_vagas
            SET enviado = 1
            WHERE id = ?
        """, (historico_id,))


# ==========================================
# CONSULTAS DO CATÁLOGO
# ==========================================

def listar_origens(nucleo):
    with conectar() as db:
        return db.execute("""
            SELECT *
            FROM origens
            WHERE nucleo = ?
              AND ativa = 1
            ORDER BY nome COLLATE NOCASE
        """, (nucleo,)).fetchall()


def listar_arquivadas():
    with conectar() as db:
        return db.execute("""
            SELECT *
            FROM origens
            WHERE ativa = 0
            ORDER BY nucleo, nome COLLATE NOCASE
        """).fetchall()


def estatisticas():
    with conectar() as db:
        return db.execute("""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(limite), 0) AS vagas,
                COALESCE(SUM(ocupadas), 0) AS ocupadas,
                COALESCE(SUM(bloqueada), 0) AS bloqueadas
            FROM origens
            WHERE ativa = 1
        """).fetchone()


def resultado(
    sucesso,
    titulo,
    descricao,
    cor,
    origem=None,
    usuario_id=None,
    historico_id=None,
):
    dados = {
        "sucesso": sucesso,
        "titulo": titulo,
        "descricao": descricao,
        "cor": cor,
        "historico_id": historico_id,
    }

    if origem is not None:
        dados["nome"] = origem["nome"]
        dados["nucleo"] = origem["nucleo"]

        dados["vagas"] = (
            f'{origem["ocupadas"]}/{origem["limite"]}'
        )

    if usuario_id is not None:
        dados["usuario_id"] = usuario_id

    return dados


def buscar_origem(
    db,
    nome,
    nucleo=None,
    incluir_arquivadas=False,
):
    nome = nome.strip()

    consulta = """
        SELECT *
        FROM origens
        WHERE nome = ? COLLATE NOCASE
    """

    parametros = [nome]

    if nucleo:
        consulta += """
            AND nucleo = ? COLLATE NOCASE
        """

        parametros.append(nucleo.strip())

    if not incluir_arquivadas:
        consulta += " AND ativa = 1"

    origens = db.execute(
        consulta,
        parametros,
    ).fetchall()

    if not origens:
        return None, resultado(
            False,
            "Origem não encontrada",
            (
                f"A origem **{nome}** não foi "
                "encontrada no catálogo solicitado.\n\n"
                "Ela pode ter sido removida ou arquivada."
            ),
            COR_ERRO,
        )

    if len(origens) > 1:
        opcoes = ", ".join(
            origem["nucleo"]
            for origem in origens
        )

        return None, resultado(
            False,
            "Núcleo necessário",
            (
                f"**{nome}** existe nos núcleos: "
                f"{opcoes}.\n\n"
                "Informe o núcleo para evitar "
                "selecionar a origem errada.\n\n"
                f"Exemplo: `{nome} | "
                f"{origens[0]['nucleo']}`"
            ),
            COR_AVISO,
        )

    return origens[0], None


def buscar_registro(db, guild_id, usuario_id):
    # Registros arquivados também são consultáveis.
    return db.execute("""
        SELECT
            r.guild_id,
            r.usuario_id,
            r.origem_id,
            r.registrado_em,
            o.nome,
            o.nucleo,
            o.ocupadas,
            o.limite,
            o.ativa
        FROM registros r
        JOIN origens o
            ON o.id = r.origem_id
        WHERE r.guild_id = ?
          AND r.usuario_id = ?
    """, (
        guild_id,
        usuario_id,
    )).fetchone()


def consultar_registro(guild_id, usuario_id):
    with conectar() as db:
        return buscar_registro(
            db,
            guild_id,
            usuario_id,
        )


def contar_registros_origem(db, origem_id):
    linha = db.execute("""
        SELECT COUNT(*) AS total
        FROM registros
        WHERE origem_id = ?
    """, (origem_id,)).fetchone()

    return linha["total"]


# ==========================================
# OCUPAR VAGA
# ==========================================

def ocupar_vaga(
    nome,
    nucleo=None,
    guild_id=None,
    usuario_id=None,
    responsavel_id=None,
):
    if guild_id is None or usuario_id is None:
        return resultado(
            False,
            "Jogador obrigatório",
            (
                "Toda nova ocupação precisa "
                "estar vinculada a um jogador.\n\n"
                "Exemplo:\n"
                "`.ocuparvaga Wayne @Jogador`"
            ),
            COR_AVISO,
        )

    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")

        origem, erro = buscar_origem(
            db,
            nome,
            nucleo,
        )

        if erro:
            return erro

        existente = buscar_registro(
            db,
            guild_id,
            usuario_id,
        )

        if existente:
            return resultado(
                False,
                "Jogador já registrado",
                (
                    f"<@{usuario_id}> já possui "
                    f"a origem **{existente['nome']}** "
                    f"no núcleo **{existente['nucleo']}**.\n\n"
                    "Cada jogador pode possuir "
                    "apenas um personagem."
                ),
                COR_AVISO,
            )

        if origem["bloqueada"]:
            return resultado(
                False,
                "Origem bloqueada",
                (
                    f"**{origem['nome']}** está "
                    "indisponível para novos registros."
                ),
                COR_AVISO,
            )

        if origem["ocupadas"] >= origem["limite"]:
            return resultado(
                False,
                "Origem lotada",
                (
                    f"Todas as vagas de "
                    f"**{origem['nome']}** "
                    "já estão ocupadas."
                ),
                COR_ERRO,
            )

        db.execute("""
            UPDATE origens
            SET ocupadas = ocupadas + 1
            WHERE id = ?
        """, (origem["id"],))

        db.execute("""
            INSERT INTO registros (
                guild_id,
                usuario_id,
                origem_id
            )
            VALUES (?, ?, ?)
        """, (
            guild_id,
            usuario_id,
            origem["id"],
        ))

        historico_id = salvar_historico(
            db,
            guild_id,
            "REGISTRO",
            origem=origem["nome"],
            nucleo=origem["nucleo"],
            usuario_id=usuario_id,
            responsavel_id=responsavel_id,
            motivo="Personagem registrado",
        )

        atualizada = db.execute("""
            SELECT *
            FROM origens
            WHERE id = ?
        """, (origem["id"],)).fetchone()

        return resultado(
            True,
            "Vaga ocupada",
            (
                f"A origem **{origem['nome']}** "
                f"foi registrada para <@{usuario_id}>.\n\n"
                "A vaga está vinculada ao jogador."
            ),
            COR_ERRO,
            atualizada,
            usuario_id,
            historico_id,
        )


# ==========================================
# LIBERAR REGISTRO DE JOGADOR
# ==========================================

def liberar_registro(
    guild_id,
    usuario_id,
    responsavel_id=None,
    motivo="Liberação manual",
    acao="LIBERACAO_REGISTRO",
):
    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")

        registro = buscar_registro(
            db,
            guild_id,
            usuario_id,
        )

        if registro is None:
            return None

        db.execute("""
            DELETE FROM registros
            WHERE guild_id = ?
              AND usuario_id = ?
        """, (
            guild_id,
            usuario_id,
        ))

        db.execute("""
            UPDATE origens
            SET ocupadas = CASE
                WHEN ocupadas > 0
                THEN ocupadas - 1
                ELSE 0
            END
            WHERE id = ?
        """, (registro["origem_id"],))

        historico_id = salvar_historico(
            db,
            guild_id,
            acao,
            origem=registro["nome"],
            nucleo=registro["nucleo"],
            usuario_id=usuario_id,
            responsavel_id=responsavel_id,
            motivo=motivo,
        )

        atualizada = db.execute("""
            SELECT *
            FROM origens
            WHERE id = ?
        """, (registro["origem_id"],)).fetchone()

        descricao = (
            f"O registro de <@{usuario_id}> "
            "foi encerrado.\n\n"
            f"A origem **{registro['nome']}** "
            "teve sua ocupação liberada."
        )

        if not atualizada["ativa"]:
            descricao += (
                "\n\nEsta origem permanece arquivada "
                "e não aceita novos registros."
            )

        return resultado(
            True,
            "Vaga liberada",
            descricao,
            COR_SUCESSO,
            atualizada,
            usuario_id,
            historico_id,
        )


# ==========================================
# LIBERAR OCUPAÇÕES MANUAIS ANTIGAS
# ==========================================

def liberar_vaga_manual(
    nome,
    nucleo=None,
    guild_id=None,
    responsavel_id=None,
):
    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")

        origem, erro = buscar_origem(
            db,
            nome,
            nucleo,
            incluir_arquivadas=True,
        )

        if erro:
            return erro

        vinculadas = contar_registros_origem(
            db,
            origem["id"],
        )

        manuais = (
            origem["ocupadas"] - vinculadas
        )

        if manuais <= 0:
            if vinculadas > 0:
                descricao = (
                    f"A ocupação de **{origem['nome']}** "
                    "está vinculada a jogadores.\n\n"
                    "Use `.liberarvaga @Jogador` "
                    "para liberar o registro correto."
                )

            else:
                descricao = (
                    f"**{origem['nome']}** não possui "
                    "ocupações manuais antigas."
                )

            return resultado(
                False,
                "Nenhuma vaga manual disponível",
                descricao,
                COR_AVISO,
            )

        db.execute("""
            UPDATE origens
            SET ocupadas = ocupadas - 1
            WHERE id = ?
        """, (origem["id"],))

        historico_id = salvar_historico(
            db,
            guild_id,
            "LIBERACAO_MANUAL",
            origem=origem["nome"],
            nucleo=origem["nucleo"],
            responsavel_id=responsavel_id,
            motivo="Correção de ocupação manual antiga",
        )

        atualizada = db.execute("""
            SELECT *
            FROM origens
            WHERE id = ?
        """, (origem["id"],)).fetchone()

        return resultado(
            True,
            "Vaga liberada",
            (
                "Uma ocupação manual antiga "
                f"de **{origem['nome']}** "
                "foi removida."
            ),
            COR_SUCESSO,
            atualizada,
            historico_id=historico_id,
        )


# ==========================================
# BLOQUEAR E DESBLOQUEAR ORIGENS
# ==========================================

def alterar_bloqueio(
    nome,
    nucleo,
    bloquear,
    guild_id,
    responsavel_id,
):
    with conectar() as db:
        db.execute("BEGIN IMMEDIATE")

        origem, erro = buscar_origem(
            db,
            nome,
            nucleo,
        )

        if erro:
            return erro

        if bool(origem["bloqueada"]) == bloquear:
            return resultado(
                False,
                (
                    "Origem já bloqueada"
                    if bloquear
                    else "Origem já disponível"
                ),
                (
                    f"**{origem['nome']}** "
                    "já está nesse estado."
                ),
                COR_AVISO,
            )

        db.execute("""
            UPDATE origens
            SET bloqueada = ?
            WHERE id = ?
        """, (
            int(bloquear),
            origem["id"],
        ))

        historico_id = salvar_historico(
            db,
            guild_id,
            (
                "BLOQUEIO"
                if bloquear
                else "DESBLOQUEIO"
            ),
            origem=origem["nome"],
            nucleo=origem["nucleo"],
            responsavel_id=responsavel_id,
            motivo=(
                "Origem bloqueada"
                if bloquear
                else "Origem desbloqueada"
            ),
        )

        atualizada = db.execute("""
            SELECT *
            FROM origens
            WHERE id = ?
        """, (origem["id"],)).fetchone()

        return resultado(
            True,
            (
                "Origem bloqueada"
                if bloquear
                else "Origem desbloqueada"
            ),
            (
                f"**{origem['nome']}** "
                + (
                    "foi bloqueada para novos registros."
                    if bloquear
                    else "voltou a aceitar registros."
                )
            ),
            COR_AVISO if bloquear else COR_SUCESSO,
            atualizada,
            historico_id=historico_id,
        )


# ==========================================
# EMBEDS
# ==========================================

def criar_embed(
    titulo,
    descricao,
    cor=COR_PRINCIPAL,
):
    embed = discord.Embed(
        title=titulo,
        description=descricao,
        color=cor,
    )

    embed.set_footer(
        text="DC REBIRTH • CENTRAL DE ORIGENS"
    )

    return embed


def contar_livres(origens):
    return sum(
        max(
            0,
            origem["limite"] - origem["ocupadas"],
        )
        for origem in origens
        if not origem["bloqueada"]
    )


def embed_principal():
    dados = estatisticas()

    embed = criar_embed(
        "CENTRAL DE ORIGENS",
        (
            "**BEM-VINDO AO DC REBIRTH**\n\n"
            "Explore as origens disponíveis "
            "para a criação de personagens.\n\n"
            "Selecione um núcleo no menu abaixo "
            "para consultar seu catálogo completo."
        ),
    )

    embed.add_field(
        name="VISÃO GERAL",
        value=(
            f"📚 **Origens cadastradas:** "
            f"`{dados['total']}`\n"
            f"🎟️ **Vagas totais:** "
            f"`{dados['vagas']}`\n"
            f"🔴 **Vagas ocupadas:** "
            f"`{dados['ocupadas']}`\n"
            f"🔒 **Origens bloqueadas:** "
            f"`{dados['bloqueadas']}`"
        ),
        inline=False,
    )

    linhas = []

    for nucleo in NUCLEOS:
        origens = listar_origens(nucleo)

        livres = contar_livres(origens)

        linhas.append(
            f"{EMOJIS[nucleo]} **{nucleo}**\n"
            f"└ `{len(origens)} origens` "
            f"· `{livres} vagas livres`"
        )

    embed.add_field(
        name="NÚCLEOS",
        value="\n\n".join(linhas),
        inline=False,
    )

    embed.add_field(
        name="COMO FUNCIONA A DISPONIBILIDADE",
        value=(
            "🟢 **Disponível** — possui vagas livres.\n"
            "🔴 **Lotada** — todas as vagas "
            "foram preenchidas.\n"
            "🔒 **Bloqueada** — não aceita "
            "novos registros."
        ),
        inline=False,
    )

    return embed


def embed_nucleo(nucleo, pagina=0):
    origens = listar_origens(nucleo)

    total = len(origens)

    paginas = max(
        1,
        math.ceil(total / POR_PAGINA),
    )

    pagina = max(
        0,
        min(pagina, paginas - 1),
    )

    inicio = pagina * POR_PAGINA

    exibidas = origens[
        inicio:inicio + POR_PAGINA
    ]

    livres = contar_livres(origens)

    bloqueadas = sum(
        1
        for origem in origens
        if origem["bloqueada"]
    )

    emoji = EMOJIS[nucleo]

    embed = criar_embed(
        f"{emoji} ORIGENS • {nucleo.upper()}",
        (
            f"**{emoji} {nucleo.upper()}**\n\n"
            "Consulte a disponibilidade "
            "das origens deste núcleo.\n\n"
            f"📚 **Origens:** `{total}`\n"
            f"🟢 **Vagas livres:** `{livres}`\n"
            f"🔒 **Bloqueadas:** `{bloqueadas}`"
        ),
        CORES[nucleo],
    )

    linhas = []

    for origem in exibidas:
        if origem["bloqueada"]:
            status = "🔒 BLOQUEADA"

        elif origem["ocupadas"] >= origem["limite"]:
            status = "🔴 LOTADA"

        else:
            status = "🟢 DISPONÍVEL"

        linhas.append(
            f"**{origem['nome']}**\n"
            f"{status} · "
            f"`{origem['ocupadas']}/{origem['limite']}` "
            "vagas"
        )

    embed.add_field(
        name="CATÁLOGO",
        value=(
            "\n\n".join(linhas)
            if linhas
            else "Nenhuma origem cadastrada."
        ),
        inline=False,
    )

    embed.add_field(
        name="NAVEGAÇÃO",
        value=(
            "Use os botões abaixo para "
            "mudar de página ou atualizar "
            "a disponibilidade."
        ),
        inline=False,
    )

    embed.set_footer(
        text=(
            "DC REBIRTH • PÁGINA "
            f"{pagina + 1}/{paginas}"
        )
    )

    return embed


def embed_resultado(dados, responsavel=None):
    if dados["sucesso"]:
        icones = {
            "Vaga ocupada": "🔴",
            "Vaga liberada": "🟢",
            "Origem bloqueada": "🔒",
            "Origem desbloqueada": "🟢",
        }

        icone = icones.get(
            dados["titulo"],
            "✅",
        )

    else:
        icone = "⚠️"

    embed = criar_embed(
        f"{icone} {dados['titulo']}",
        dados["descricao"],
        dados["cor"],
    )

    if dados["sucesso"]:
        embed.add_field(
            name="Origem",
            value=dados["nome"],
            inline=True,
        )

        embed.add_field(
            name="Núcleo",
            value=dados["nucleo"],
            inline=True,
        )

        embed.add_field(
            name="Ocupação",
            value=dados["vagas"],
            inline=True,
        )

    if responsavel is not None:
        embed.set_footer(
            text=(
                "DC REBIRTH • Responsável: "
                f"{responsavel.display_name}"
            )
        )

    return embed


def embed_registro(usuario_id, registro):
    embed = criar_embed(
        "REGISTRO DE PERSONAGEM",
        (
            f"**Jogador:** <@{usuario_id}>\n\n"
            "Personagem atualmente vinculado "
            "à conta."
        ),
    )

    embed.add_field(
        name="Origem",
        value=registro["nome"],
        inline=True,
    )

    embed.add_field(
        name="Núcleo",
        value=registro["nucleo"],
        inline=True,
    )

    embed.add_field(
        name="Situação",
        value=(
            "Registrado"
            if registro["ativa"]
            else "Registrado • Origem arquivada"
        ),
        inline=True,
    )

    embed.add_field(
        name="Registrado em",
        value=registro["registrado_em"],
        inline=False,
    )

    return embed


# ==========================================
# CENTRAL DE AJUDA
# ==========================================

def embed_ajuda():
    embed = criar_embed(
        "CENTRAL DE AJUDA • ORIGENS",
        (
            "**BEM-VINDO À CENTRAL DE COMANDOS**\n\n"
            "Consulte e administre as origens "
            "do DC Rebirth."
        ),
    )

    embed.add_field(
        name="CONSULTA",
        value=(
            "**`.vagas`**\n"
            "Abre o painel com os nove núcleos.\n\n"
            "**`.ajudavagas`**\n"
            "Mostra esta central de ajuda."
        ),
        inline=False,
    )

    embed.add_field(
        name="REGISTRADORES",
        value=(
            "**`.ocuparvaga Wayne @Jogador`**\n"
            "Registra uma origem para um jogador. "
            "A menção é obrigatória.\n\n"
            "**`.liberarvaga @Jogador`**\n"
            "Encerra o registro do jogador.\n\n"
            "**`.registro @Jogador`**\n"
            "Consulta o personagem registrado.\n\n"
            "**`.liberarvaga Wayne`**\n"
            "Corrige uma ocupação manual antiga."
        ),
        inline=False,
    )

    embed.add_field(
        name="ADMINISTRAÇÃO",
        value=(
            "**`.bloquearorigem Wayne`**\n"
            "Bloqueia novos registros.\n\n"
            "**`.liberarorigem Wayne`**\n"
            "Desbloqueia uma origem.\n\n"
            "**`.historicovagas`**\n"
            "Mostra as últimas dez atividades.\n\n"
            "**`.origensarquivadas`**\n"
            "Consulta as origens removidas do catálogo.\n\n"
            "**`.sincronizarvagas`**\n"
            "Sincroniza o catálogo carregado com o banco."
        ),
        inline=False,
    )

    embed.add_field(
        name="ORIGENS EM NÚCLEOS DIFERENTES",
        value=(
            "Quando uma origem existir em mais "
            "de um núcleo, informe o núcleo.\n\n"
            "**Exemplos:**\n"
            "`.ocuparvaga Snart | Metahumanos @Jogador`\n"
            "`.ocuparvaga Thal | Lanternas @Jogador`\n"
            "`.ocuparvaga Stone | Civis @Jogador`\n"
            "`.ocuparvaga Hyde | Humano @Jogador`"
        ),
        inline=False,
    )

    embed.add_field(
        name="ORIGENS COM DUAS VAGAS",
        value=(
            "🧬 **Markov** — 2 vagas\n"
            "🧬 **Flinders** — 2 vagas\n"
            "Cada vaga pode pertencer "
            "a um jogador diferente."
        ),
        inline=False,
    )

    embed.add_field(
        name="AUTOMAÇÕES",
        value=(
            "O bot libera automaticamente "
            "a origem quando o jogador recebe "
            "o cargo **Não Registrado** "
            "ou sai do servidor.\n\n"
            "Origens removidas do catálogo são "
            "arquivadas sem apagar registros.\n\n"
            "As atividades são registradas "
            "no histórico e no canal de logs."
        ),
        inline=False,
    )

    embed.add_field(
        name="ORDEM DE REGISTRO",
        value=(
            "**1.** Aprovar a ficha.\n"
            "**2.** Executar "
            "`.ocuparvaga Origem @Jogador`.\n"
            "**3.** Aguardar a confirmação.\n"
            "**4.** Retirar o cargo Não Registrado."
        ),
        inline=False,
    )

    return embed


# ==========================================
# LOGS
# ==========================================

ACOES = {
    "REGISTRO": (
        "PERSONAGEM REGISTRADO",
        "🟢",
        COR_SUCESSO,
    ),

    "OCUPACAO_MANUAL": (
        "VAGA OCUPADA MANUALMENTE",
        "🔴",
        COR_ERRO,
    ),

    "LIBERACAO_REGISTRO": (
        "REGISTRO ENCERRADO",
        "🟢",
        COR_SUCESSO,
    ),

    "LIBERACAO_MANUAL": (
        "VAGA LIBERADA MANUALMENTE",
        "🟢",
        COR_SUCESSO,
    ),

    "RESET_CARGO": (
        "RESET AUTOMÁTICO",
        "🔄",
        COR_AVISO,
    ),

    "SAIDA_SERVIDOR": (
        "JOGADOR SAIU DO SERVIDOR",
        "🚪",
        COR_AVISO,
    ),

    "BLOQUEIO": (
        "ORIGEM BLOQUEADA",
        "🔒",
        COR_ERRO,
    ),

    "DESBLOQUEIO": (
        "ORIGEM DESBLOQUEADA",
        "🔓",
        COR_SUCESSO,
    ),
}


def embed_log(evento):
    titulo, emoji, cor = ACOES.get(
        evento["acao"],
        (
            "ATIVIDADE REGISTRADA",
            "📋",
            COR_PRINCIPAL,
        ),
    )

    embed = discord.Embed(
        title=f"{emoji} {titulo}",
        description=(
            "Uma atividade foi registrada "
            "na Central de Origens."
        ),
        color=cor,
    )

    if evento["origem"]:
        embed.add_field(
            name="ORIGEM",
            value=evento["origem"],
            inline=True,
        )

    if evento["nucleo"]:
        embed.add_field(
            name="NÚCLEO",
            value=evento["nucleo"],
            inline=True,
        )

    if evento["usuario_id"]:
        embed.add_field(
            name="JOGADOR",
            value=f"<@{evento['usuario_id']}>",
            inline=False,
        )

    if evento["responsavel_id"]:
        responsavel = (
            f"<@{evento['responsavel_id']}>"
        )

    else:
        responsavel = "Sistema automático"

    embed.add_field(
        name="RESPONSÁVEL",
        value=responsavel,
        inline=False,
    )

    if evento["motivo"]:
        embed.add_field(
            name="MOTIVO",
            value=evento["motivo"],
            inline=False,
        )

    try:
        data = datetime.strptime(
            evento["criado_em"],
            "%Y-%m-%d %H:%M:%S",
        ).replace(tzinfo=timezone.utc)

        embed.timestamp = data

    except (ValueError, TypeError):
        embed.timestamp = discord.utils.utcnow()

    embed.set_footer(
        text=(
            "DC REBIRTH • REGISTRO "
            f"#{evento['id']}"
        )
    )

    return embed


def embed_historico(eventos):
    embed = criar_embed(
        "HISTÓRICO DE ORIGENS",
        (
            "Últimas atividades registradas "
            "no sistema de vagas."
        ),
    )

    if not eventos:
        embed.add_field(
            name="NENHUMA ATIVIDADE",
            value="Ainda não existem logs registrados.",
            inline=False,
        )

        return embed

    linhas = []

    for evento in eventos:
        titulo, emoji, _ = ACOES.get(
            evento["acao"],
            (
                "ATIVIDADE",
                "📋",
                COR_PRINCIPAL,
            ),
        )

        origem = (
            evento["origem"]
            or "Não informada"
        )

        linhas.append(
            f"{emoji} **#{evento['id']} • {titulo}**\n"
            f"└ {origem} • "
            f"{evento['criado_em']} UTC"
        )

    # Evita exceder o limite dos campos do Discord.
    bloco = ""
    numero = 1

    for linha in linhas:
        candidato = (
            f"{bloco}\n\n{linha}"
            if bloco
            else linha
        )

        if len(candidato) > 1024:
            embed.add_field(
                name=f"ATIVIDADES • {numero}",
                value=bloco,
                inline=False,
            )

            numero += 1
            bloco = linha

        else:
            bloco = candidato

    if bloco:
        embed.add_field(
            name=f"ATIVIDADES • {numero}",
            value=bloco,
            inline=False,
        )

    embed.add_field(
        name="DETALHES",
        value=(
            "Os logs completos, incluindo "
            "jogadores e responsáveis, "
            "são enviados ao canal de registros."
        ),
        inline=False,
    )

    return embed


# ==========================================
# PAINEL INTERATIVO
# ==========================================

class ViewSegura(discord.ui.View):

    async def on_error(
        self,
        interaction,
        error,
        item,
    ):
        logger.error(
            "Erro no painel de vagas",
            exc_info=(
                type(error),
                error,
                error.__traceback__,
            ),
        )

        aviso = criar_embed(
            "Não foi possível continuar",
            "Ocorreu um erro. Tente novamente.",
            COR_ERRO,
        )

        try:
            if interaction.response.is_done():
                await interaction.followup.send(
                    embed=aviso,
                    ephemeral=True,
                )

            else:
                await interaction.response.send_message(
                    embed=aviso,
                    ephemeral=True,
                )

        except discord.HTTPException:
            logger.exception(
                "Erro ao responder interação."
            )


class PaginasVagas(ViewSegura):

    def __init__(self, nucleo, pagina=0):
        super().__init__(timeout=600)

        self.nucleo = nucleo

        total = len(
            listar_origens(nucleo)
        )

        self.total_paginas = max(
            1,
            math.ceil(total / POR_PAGINA),
        )

        self.pagina = max(
            0,
            min(
                pagina,
                self.total_paginas - 1,
            ),
        )

        self.anterior.disabled = (
            self.pagina <= 0
        )

        self.proxima.disabled = (
            self.pagina >= self.total_paginas - 1
        )

    async def mudar_pagina(self, interaction):
        nova_view = PaginasVagas(
            self.nucleo,
            self.pagina,
        )

        await interaction.response.edit_message(
            embed=embed_nucleo(
                self.nucleo,
                nova_view.pagina,
            ),
            view=nova_view,
        )

        self.stop()

    @discord.ui.button(
        label="Anterior",
        emoji="◀️",
        style=discord.ButtonStyle.secondary,
    )
    async def anterior(
        self,
        interaction,
        button,
    ):
        self.pagina = max(
            0,
            self.pagina - 1,
        )

        await self.mudar_pagina(interaction)

    @discord.ui.button(
        label="Próxima",
        emoji="▶️",
        style=discord.ButtonStyle.primary,
    )
    async def proxima(
        self,
        interaction,
        button,
    ):
        self.pagina = min(
            self.total_paginas - 1,
            self.pagina + 1,
        )

        await self.mudar_pagina(interaction)

    @discord.ui.button(
        label="Atualizar",
        emoji="🔄",
        style=discord.ButtonStyle.success,
    )
    async def atualizar_botao(
        self,
        interaction,
        button,
    ):
        await self.mudar_pagina(interaction)


class SeletorNucleos(discord.ui.Select):

    def __init__(self):
        opcoes = []

        for nucleo in NUCLEOS:
            opcoes.append(
                discord.SelectOption(
                    label=nucleo,
                    value=nucleo,
                    emoji=EMOJIS[nucleo],
                    description=(
                        "Consultar origens do "
                        f"núcleo {nucleo}"
                    ),
                )
            )

        super().__init__(
            placeholder="Selecione um núcleo...",
            options=opcoes,
            min_values=1,
            max_values=1,
            custom_id="painel_vagas:selecionar:v1",
        )

    async def callback(self, interaction):
        await interaction.response.defer(
            ephemeral=True,
            thinking=True,
        )

        nucleo = self.values[0]

        await interaction.edit_original_response(
            embed=embed_nucleo(nucleo),
            view=PaginasVagas(nucleo),
        )


class PainelVagas(ViewSegura):

    def __init__(self):
        super().__init__(timeout=None)

        self.add_item(
            SeletorNucleos()
        )


# ==========================================
# INTERPRETAÇÃO DE COMANDOS
# ==========================================

def interpretar_nome(texto):
    partes = [
        parte.strip()
        for parte in texto.split("|", 1)
    ]

    nome = partes[0]

    nucleo = (
        partes[1]
        if len(partes) > 1
        else None
    )

    if nucleo:
        # Permite informar o núcleo sem depender
        # de maiúsculas ou minúsculas.
        for configurado in NUCLEOS:
            if configurado.casefold() == nucleo.casefold():
                nucleo = configurado
                break

    return nome, nucleo


def extrair_usuario(texto):
    texto = texto.strip()

    padrao = (
        r"^(.*?)\s+"
        r"(?:<@!?(\d{15,22})>|(\d{15,22}))$"
    )

    encontrado = re.fullmatch(
        padrao,
        texto,
    )

    if encontrado:
        origem = encontrado.group(1).strip()

        usuario_id = int(
            encontrado.group(2)
            or encontrado.group(3)
        )

        return origem, usuario_id

    apenas_usuario = re.fullmatch(
        r"(?:<@!?(\d{15,22})>|(\d{15,22}))",
        texto,
    )

    if apenas_usuario:
        usuario_id = int(
            apenas_usuario.group(1)
            or apenas_usuario.group(2)
        )

        return "", usuario_id

    return texto, None


async def obter_membro(guild, usuario_id):
    membro = guild.get_member(usuario_id)

    if membro is not None:
        return membro

    try:
        return await guild.fetch_member(usuario_id)

    except discord.NotFound:
        return None

    except discord.HTTPException:
        logger.exception(
            "Falha ao consultar membro %s",
            usuario_id,
        )

        return None


# ==========================================
# COG PRINCIPAL
# ==========================================

class SistemaVagas(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self._lock_logs = asyncio.Lock()

    # ======================================
    # ENVIO DOS LOGS
    # ======================================

    async def enviar_logs_pendentes(
        self,
        guild_id,
    ):
        async with self._lock_logs:
            canal = self.bot.get_channel(
                CANAL_LOGS
            )

            if canal is None:
                try:
                    canal = await self.bot.fetch_channel(
                        CANAL_LOGS
                    )

                except discord.HTTPException:
                    logger.exception(
                        "Canal de logs inacessível: %s",
                        CANAL_LOGS,
                    )

                    return

            if getattr(canal, "guild", None) is None:
                logger.warning(
                    "O destino dos logs não "
                    "é um canal de servidor."
                )

                return

            if canal.guild.id != guild_id:
                logger.warning(
                    "Canal de logs pertence "
                    "a outro servidor."
                )

                return

            while True:
                eventos = historico_pendente(
                    guild_id,
                    limite=25,
                )

                if not eventos:
                    return

                for evento in eventos:
                    try:
                        await canal.send(
                            embed=embed_log(evento),
                            allowed_mentions=(
                                discord.AllowedMentions.none()
                            ),
                        )

                    except discord.HTTPException:
                        logger.exception(
                            "Falha ao enviar log #%s",
                            evento["id"],
                        )

                        return

                    marcar_historico_enviado(
                        evento["id"]
                    )

                if len(eventos) < 25:
                    return

    async def publicar_log(self, guild_id):
        try:
            await self.enviar_logs_pendentes(
                guild_id
            )

        except Exception:
            logger.exception(
                "Erro inesperado no envio de logs."
            )

    # ======================================
    # CONSULTA
    # ======================================

    @commands.command(name="vagas")
    @commands.guild_only()
    async def vagas(self, ctx):
        await ctx.send(
            embed=embed_principal(),
            view=PainelVagas(),
        )

    @commands.command(name="ajudavagas")
    @commands.guild_only()
    async def ajudavagas(self, ctx):
        await ctx.send(
            embed=embed_ajuda()
        )

    @commands.command(name="historicovagas")
    @commands.guild_only()
    @permissao_admin()
    async def historicovagas(self, ctx):
        eventos = consultar_historico(
            ctx.guild.id,
            limite=10,
        )

        await ctx.send(
            embed=embed_historico(eventos)
        )

    # ======================================
    # SINCRONIZAÇÃO MANUAL
    # ======================================

    @commands.command(name="sincronizarvagas")
    @commands.guild_only()
    @permissao_admin()
    async def sincronizarvagas(self, ctx):
        resumo = iniciar_banco()

        embed = criar_embed(
            "CATÁLOGO SINCRONIZADO",
            (
                "O catálogo carregado pelo bot foi "
                "sincronizado com o banco de dados.\n\n"
                f"📚 **Origens ativas:** "
                f"`{resumo['ativas']}`\n"
                f"➕ **Novas origens:** "
                f"`{resumo['novas']}`\n"
                f"📦 **Arquivadas nesta sincronização:** "
                f"`{resumo['arquivadas']}`\n"
                f"🔄 **Reativadas:** "
                f"`{resumo['reativadas']}`\n"
                f"🗃️ **Total arquivado:** "
                f"`{resumo['total_arquivadas']}`\n\n"
                "Os registros dos jogadores foram preservados.\n\n"
                "Se você alterou o arquivo vagas.py, "
                "reinicie o bot para carregar as alterações."
            ),
            COR_SUCESSO,
        )

        await ctx.send(embed=embed)

    # ======================================
    # CONSULTAR ORIGENS ARQUIVADAS
    # ======================================

    @commands.command(name="origensarquivadas")
    @commands.guild_only()
    @permissao_admin()
    async def origensarquivadas(self, ctx):
        origens = listar_arquivadas()

        if not origens:
            await ctx.send(
                embed=criar_embed(
                    "ORIGENS ARQUIVADAS",
                    "Nenhuma origem está arquivada.",
                    COR_SUCESSO,
                )
            )

            return

        linhas = []

        for origem in origens:
            linhas.append(
                f"📦 **{origem['nome']}** "
                f"— {origem['nucleo']}\n"
                f"└ `{origem['ocupadas']}` "
                "ocupações preservadas"
            )

        por_pagina = 15

        paginas = math.ceil(
            len(linhas) / por_pagina
        )

        for pagina in range(paginas):
            inicio = pagina * por_pagina

            exibidas = linhas[
                inicio:inicio + por_pagina
            ]

            embed = criar_embed(
                "ORIGENS ARQUIVADAS",
                (
                    f"**Total arquivado:** "
                    f"`{len(origens)}`\n\n"
                    + "\n\n".join(exibidas)
                    + "\n\nEstas origens não aceitam "
                    "novos registros."
                ),
                COR_AVISO,
            )

            embed.set_footer(
                text=(
                    "DC REBIRTH • ARQUIVO • "
                    f"{pagina + 1}/{paginas}"
                )
            )

            await ctx.send(embed=embed)

    # ======================================
    # OCUPAR VAGA
    # ======================================

    @commands.command(name="ocuparvaga")
    @commands.guild_only()
    @permissao_registrador()
    async def ocuparvaga(
        self,
        ctx,
        *,
        dados: str,
    ):
        texto_origem, usuario_id = extrair_usuario(
            dados
        )

        nome, nucleo = interpretar_nome(
            texto_origem
        )

        if not nome:
            await ctx.send(
                embed=criar_embed(
                    "Origem não informada",
                    (
                        "Informe uma origem.\n\n"
                        "Exemplo:\n"
                        "`.ocuparvaga Wayne @Jogador`"
                    ),
                    COR_AVISO,
                )
            )

            return

        if usuario_id is None:
            await ctx.send(
                embed=criar_embed(
                    "Jogador obrigatório",
                    (
                        "Toda origem deve ser vinculada "
                        "a um jogador do servidor.\n\n"
                        "**Forma correta:**\n"
                        "`.ocuparvaga Wayne @Jogador`\n\n"
                        "**Origem em mais de um núcleo:**\n"
                        "`.ocuparvaga Snart | Metahumanos @Jogador`"
                    ),
                    COR_AVISO,
                )
            )

            return

        membro = await obter_membro(
            ctx.guild,
            usuario_id,
        )

        if membro is None:
            await ctx.send(
                embed=criar_embed(
                    "Jogador não encontrado",
                    (
                        "Não foi possível encontrar "
                        "esse jogador no servidor."
                    ),
                    COR_ERRO,
                )
            )

            return

        if membro.bot:
            await ctx.send(
                embed=criar_embed(
                    "Registro inválido",
                    (
                        "Não é possível registrar "
                        "personagens para bots."
                    ),
                    COR_AVISO,
                )
            )

            return

        dados_resultado = ocupar_vaga(
            nome=nome,
            nucleo=nucleo,
            guild_id=ctx.guild.id,
            usuario_id=usuario_id,
            responsavel_id=ctx.author.id,
        )

        await ctx.send(
            embed=embed_resultado(
                dados_resultado,
                ctx.author,
            )
        )

        if dados_resultado["historico_id"]:
            await self.publicar_log(
                ctx.guild.id
            )

    # ======================================
    # LIBERAR VAGA
    # ======================================

    @commands.command(name="liberarvaga")
    @commands.guild_only()
    @permissao_registrador()
    async def liberarvaga(
        self,
        ctx,
        *,
        dados: str,
    ):
        texto_origem, usuario_id = extrair_usuario(
            dados
        )

        if usuario_id is not None:
            dados_resultado = liberar_registro(
                ctx.guild.id,
                usuario_id,
                responsavel_id=ctx.author.id,
                motivo="Liberação por comando",
                acao="LIBERACAO_REGISTRO",
            )

            if dados_resultado is None:
                dados_resultado = resultado(
                    False,
                    "Registro não encontrado",
                    (
                        f"<@{usuario_id}> não possui "
                        "personagem vinculado."
                    ),
                    COR_AVISO,
                )

        else:
            nome, nucleo = interpretar_nome(
                texto_origem
            )

            dados_resultado = liberar_vaga_manual(
                nome,
                nucleo,
                guild_id=ctx.guild.id,
                responsavel_id=ctx.author.id,
            )

        await ctx.send(
            embed=embed_resultado(
                dados_resultado,
                ctx.author,
            )
        )

        if dados_resultado["historico_id"]:
            await self.publicar_log(
                ctx.guild.id
            )

    # ======================================
    # CONSULTAR REGISTRO
    # ======================================

    @commands.command(name="registro")
    @commands.guild_only()
    @permissao_registrador()
    async def registro(
        self,
        ctx,
        *,
        jogador: discord.Member,
    ):
        registro = consultar_registro(
            ctx.guild.id,
            jogador.id,
        )

        if registro is None:
            await ctx.send(
                embed=criar_embed(
                    "Registro não encontrado",
                    (
                        f"{jogador.mention} não possui "
                        "um personagem registrado."
                    ),
                    COR_AVISO,
                )
            )

            return

        await ctx.send(
            embed=embed_registro(
                jogador.id,
                registro,
            )
        )

    # ======================================
    # BLOQUEAR ORIGEM
    # ======================================

    @commands.command(name="bloquearorigem")
    @commands.guild_only()
    @permissao_admin()
    async def bloquearorigem(
        self,
        ctx,
        *,
        origem: str,
    ):
        nome, nucleo = interpretar_nome(
            origem
        )

        dados_resultado = alterar_bloqueio(
            nome,
            nucleo,
            True,
            ctx.guild.id,
            ctx.author.id,
        )

        await ctx.send(
            embed=embed_resultado(
                dados_resultado,
                ctx.author,
            )
        )

        if dados_resultado["historico_id"]:
            await self.publicar_log(
                ctx.guild.id
            )

    # ======================================
    # DESBLOQUEAR ORIGEM
    # ======================================

    @commands.command(name="liberarorigem")
    @commands.guild_only()
    @permissao_admin()
    async def liberarorigem(
        self,
        ctx,
        *,
        origem: str,
    ):
        nome, nucleo = interpretar_nome(
            origem
        )

        dados_resultado = alterar_bloqueio(
            nome,
            nucleo,
            False,
            ctx.guild.id,
            ctx.author.id,
        )

        await ctx.send(
            embed=embed_resultado(
                dados_resultado,
                ctx.author,
            )
        )

        if dados_resultado["historico_id"]:
            await self.publicar_log(
                ctx.guild.id
            )

    # ======================================
    # RESET AUTOMÁTICO POR CARGO
    # ======================================

    @commands.Cog.listener()
    async def on_member_update(
        self,
        before,
        after,
    ):
        cargos_antes = {
            cargo.id
            for cargo in before.roles
        }

        cargos_depois = {
            cargo.id
            for cargo in after.roles
        }

        recebeu_cargo = (
            CARGO_NAO_REGISTRADO not in cargos_antes
            and CARGO_NAO_REGISTRADO in cargos_depois
        )

        if not recebeu_cargo:
            return

        try:
            liberado = liberar_registro(
                after.guild.id,
                after.id,
                motivo=(
                    "Jogador recebeu o cargo "
                    "Não Registrado"
                ),
                acao="RESET_CARGO",
            )

            if liberado is not None:
                logger.info(
                    "Registro liberado por cargo: "
                    "guild=%s usuario=%s origem=%s",
                    after.guild.id,
                    after.id,
                    liberado["nome"],
                )

                await self.publicar_log(
                    after.guild.id
                )

        except Exception:
            logger.exception(
                "Erro no reset automático: %s",
                after.id,
            )

    # ======================================
    # LIBERAÇÃO POR SAÍDA DO SERVIDOR
    # ======================================

    @commands.Cog.listener()
    async def on_raw_member_remove(
        self,
        payload,
    ):
        try:
            liberado = liberar_registro(
                payload.guild_id,
                payload.user.id,
                motivo="Jogador saiu do servidor",
                acao="SAIDA_SERVIDOR",
            )

            if liberado is not None:
                logger.info(
                    "Registro liberado por saída: "
                    "guild=%s usuario=%s origem=%s",
                    payload.guild_id,
                    payload.user.id,
                    liberado["nome"],
                )

                await self.publicar_log(
                    payload.guild_id
                )

        except Exception:
            logger.exception(
                "Erro na liberação por saída: %s",
                payload.user.id,
            )

    # ======================================
    # ERROS DE COMANDOS
    # ======================================

    async def cog_command_error(
        self,
        ctx,
        error,
    ):
        if isinstance(
            error,
            commands.CheckFailure,
        ):
            await ctx.send(
                embed=criar_embed(
                    "Acesso restrito",
                    (
                        "Você não possui permissão "
                        "para utilizar este comando."
                    ),
                    COR_ERRO,
                )
            )

            return

        if isinstance(
            error,
            commands.MissingRequiredArgument,
        ):
            await ctx.send(
                embed=criar_embed(
                    "Informação necessária",
                    (
                        "Faltou informar um argumento.\n\n"
                        "Use `.ajudavagas` para "
                        "consultar os exemplos."
                    ),
                    COR_AVISO,
                )
            )

            return

        if isinstance(
            error,
            commands.BadArgument,
        ):
            await ctx.send(
                embed=criar_embed(
                    "Argumento inválido",
                    (
                        "Não foi possível identificar "
                        "o jogador ou a informação "
                        "fornecida.\n\n"
                        "Use `.ajudavagas`."
                    ),
                    COR_AVISO,
                )
            )

            return

        logger.error(
            "Erro em comando de vagas",
            exc_info=(
                type(error),
                error,
                error.__traceback__,
            ),
        )

        await ctx.send(
            embed=criar_embed(
                "Erro ao executar comando",
                (
                    "Ocorreu um erro inesperado. "
                    "Consulte o terminal do bot."
                ),
                COR_ERRO,
            )
        )


# ==========================================
# INICIALIZAÇÃO
# ==========================================

async def setup(bot):
    resumo = iniciar_banco()

    await bot.add_cog(
        SistemaVagas(bot)
    )

    bot.add_view(
        PainelVagas()
    )

    dados = estatisticas()

    print(
        "\n[VAGAS] Sistema de origens carregado."
    )

    print(
        "[VAGAS] Sincronização automática: ATIVA"
    )

    print(
        "[VAGAS] Núcleos disponíveis: "
        f"{len(NUCLEOS)}"
    )

    print(
        "[VAGAS] Origens ativas: "
        f"{resumo['ativas']}"
    )

    print(
        "[VAGAS] Vagas totais: "
        f"{dados['vagas']}"
    )

    print(
        "[VAGAS] Novas origens: "
        f"{resumo['novas']}"
    )

    print(
        "[VAGAS] Origens arquivadas nesta inicialização: "
        f"{resumo['arquivadas']}"
    )

    print(
        "[VAGAS] Origens reativadas: "
        f"{resumo['reativadas']}"
    )

    print(
        "[VAGAS] Total de origens arquivadas: "
        f"{resumo['total_arquivadas']}"
    )

    print(
        "[VAGAS] Contagem por núcleo:"
    )

    for nucleo in NUCLEOS:
        origens = listar_origens(nucleo)

        print(
            f"[VAGAS] {nucleo}: "
            f"{len(origens)} origens"
        )

    print(
        "[VAGAS] Vagas especiais: "
        "Markov=2, Flinders=2"
    )

    print(
        "[VAGAS] Registro obrigatório "
        "por jogador: ATIVO"
    )

    print(
        "[VAGAS] Preservação de registros: ATIVA"
    )

    print(
        "[VAGAS] Canal de logs: "
        f"{CANAL_LOGS}\n"
    )

    if not bot.intents.members:
        logger.warning(
            "intents.members está desativado "
            "no código do bot."
        )
