
import asyncio
import logging
import re
import unicodedata

import discord
from discord.ext import commands

import vagas


# ==========================================
# DC REBIRTH - SETAGEM AUTOMÁTICA
# COMANDO: .setar
# ==========================================

logger = logging.getLogger("dc_rebirth.setagem")

FORUM_SETAGEM = 1498115482211844157

CARGO_NAO_REGISTRADO = 1528788681970810952
CARGO_REGISTRADO = 1528240186402537613
CARGO_IDENTIDADE = 1528837177163911401
CARGO_MAESTRIA = 1528798765216038942


# ==========================================
# CARGOS DE NÚCLEO
# ==========================================

CARGOS_NUCLEO = {
    "Civis": 1528831801559089336,
    "Místico": 1528831804478455899,
    "Humano": 1528831809058508881,
    "Metahumanos": 1528831812103700711,
    "Lanternas": 1528831814628806837,
    "Cósmico": 1528831817267023922,
    "Mitológico": 1528831819246473458,
    "Biônico": 1570562288778219601,
}

# Vips permanece sem cargo de núcleo.


# ==========================================
# CARGOS DE ESCALA
# ==========================================

CARGOS_ESCALA = {
    "cosmica": 1528798014507057343,
    "extraterrestre": 1528798018135130112,
    "mistica": 1528798021263954083,
    "mitologica": 1528798366996107465,
    "meta": 1528798372566274218,
    "apice": 1528798376047546659,
    "comum": 1528798379453321356,
}


# ==========================================
# CARGOS DE ÍNDOLE
# ==========================================

CARGOS_INDOLE = {
    "heroi": 1528795789122343062,
    "heroina": 1528795789122343062,
    "vilao": 1528795808948949246,
    "vila": 1528795808948949246,
    "anti heroi": 1528795850078425150,
    "anti heroina": 1528795850078425150,
}


# ==========================================
# CARGOS DE GÊNERO
# ==========================================

CARGOS_GENERO = {
    "masculino": 1498901212462841887,
    "feminino": 1498901241680367628,
    "nao binario": 1498901268259934249,
    "nao binaria": 1498901268259934249,
}


# ==========================================
# DESEMPATE DE NÚCLEOS
# ==========================================

# Apenas auxilia quando uma origem aparece
# em vários núcleos.
#
# Não valida os benefícios das famílias.

ESCALA_NUCLEO = {
    "cosmica": "Cósmico",
    "extraterrestre": "Cósmico",
    "mistica": "Místico",
    "mitologica": "Mitológico",
    "meta": "Metahumanos",
}


# ==========================================
# NOMES ALTERNATIVOS DOS CAMPOS
# ==========================================

ALIASES_CAMPOS = {
    "nome": [
        "nome",
        "nome completo",
        "nome do personagem",
        "identidade civil",
        "personagem",
    ],
    "genero": [
        "genero",
        "sexo",
        "identidade de genero",
    ],
    "origem": [
        "origem",
        "familia",
        "familia de origem",
        "linhagem",
    ],
    "escala": [
        "escala",
        "escala de poder",
        "nivel de escala",
    ],
    "indole": [
        "indole",
        "alinhamento",
        "alinhamento moral",
        "moralidade",
    ],
    "nucleo": [
        "nucleo",
        "nucleo de origem",
    ],
    "especialidades": [
        "especialidades",
        "especialidade",
    ],
}


OBRIGATORIOS = {
    "nome": "Nome",
    "genero": "Gênero",
    "origem": "Origem",
    "escala": "Escala",
    "indole": "Índole",
}


# ==========================================
# NORMALIZAÇÃO DE TEXTO
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize(
        "NFKC",
        str(texto)
    )

    texto = unicodedata.normalize(
        "NFKD",
        texto.casefold()
    )

    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    texto = texto.replace("_", " ")
    texto = texto.replace("-", " ")

    return " ".join(texto.split())


def limpar_rotulo(texto):
    texto = normalizar(texto)

    texto = re.sub(
        r"[^\w\s]",
        " ",
        texto
    )

    return " ".join(texto.split())


def limpar_valor(texto):
    texto = str(texto).strip()

    texto = re.sub(
        r"^[\s*_`~>•⊹﹒]+",
        "",
        texto
    )

    texto = re.sub(
        r"[\s*_`~]+$",
        "",
        texto
    )

    return texto.strip()


def valor_valido(valor):
    if not valor:
        return False

    valor = normalizar(valor)

    invalidos = {
        "",
        ".",
        "...",
        "-",
        "a definir",
        "pendente",
        "insira aqui",
        "preencha aqui",
        "coloque aqui",
        "escreva aqui",
    }

    if valor in invalidos:
        return False

    if valor.startswith("insira aqui"):
        return False

    return True


MAPA_CAMPOS = {}

for campo, nomes in ALIASES_CAMPOS.items():
    for nome in nomes:
        MAPA_CAMPOS[limpar_rotulo(nome)] = campo


def identificar_campo(texto):
    return MAPA_CAMPOS.get(
        limpar_rotulo(texto)
    )


# ==========================================
# LIMPEZA DE LINHAS DECORADAS
# ==========================================

def limpar_linha(linha):
    linha = unicodedata.normalize(
        "NFKC",
        str(linha)
    )

    linha = linha.strip()

    linha = re.sub(
        r"^[>•⊹﹒⭑𓂃✦✧➤►┃│]+\s*",
        "",
        linha
    )

    linha = linha.replace("**", "")
    linha = linha.replace("__", "")
    linha = linha.replace("`", "")

    return linha.strip()


# ==========================================
# LEITOR FLEXÍVEL DE FICHAS
# ==========================================

# Suporta formatos como:
#
# Nome: Bruce Wayne
# Nome - Bruce Wayne
# Nome ➜ Bruce Wayne
# **Nome:** Bruce Wayne
# > ⊹﹒**Nome** ⤙︰__Bruce Wayne__
#
# Também aceita rótulo e valor em
# linhas separadas.

SEPARADORES = re.compile(
    r"\s*(?:"
    r"⤙\s*[︰:]?|"
    r"➜|➤|→|⇒|"
    r"[︰:：=|]|"
    r"\s[-–—]\s"
    r")\s*"
)


def extrair_campos(conteudo):
    dados = {}

    linhas = conteudo.splitlines()

    for indice, original in enumerate(linhas):
        linha = limpar_linha(original)

        if not linha:
            continue

        encontrado = SEPARADORES.search(linha)

        if encontrado:
            rotulo = linha[:encontrado.start()]
            valor = linha[encontrado.end():]

            campo = identificar_campo(rotulo)

            if campo:
                valor = limpar_valor(valor)

                if valor_valido(valor):
                    dados[campo] = valor

                continue

        # Rótulo em uma linha e valor na próxima.
        campo = identificar_campo(
            linha.rstrip(":︰")
        )

        if not campo:
            continue

        for proxima_original in linhas[
            indice + 1:indice + 5
        ]:
            proxima = limpar_linha(
                proxima_original
            )

            if not proxima:
                continue

            if identificar_campo(
                proxima.rstrip(":︰")
            ):
                break

            separador = SEPARADORES.search(proxima)

            if separador:
                possivel_rotulo = proxima[
                    :separador.start()
                ]

                if identificar_campo(
                    possivel_rotulo
                ):
                    break

            valor = limpar_valor(proxima)

            if valor_valido(valor):
                dados[campo] = valor

            break

    return dados


# ==========================================
# LER O HISTÓRICO DO TÓPICO
# ==========================================

async def ler_ficha_completa(
    thread,
    autor_id,
    comando_id
):
    """
    Lê as mensagens do autor do tópico
    anteriores ao comando .setar.

    Ignora:
    - Outros jogadores
    - Bots
    - Mensagens de comando

    Os valores mais recentes substituem
    os anteriores.
    """

    ficha = {}
    quantidade = 0

    async for mensagem in thread.history(
        limit=None,
        before=discord.Object(id=comando_id),
        oldest_first=True
    ):
        if mensagem.author.bot:
            continue

        if mensagem.author.id != autor_id:
            continue

        conteudo = mensagem.content.strip()

        if not conteudo:
            continue

        if conteudo.startswith("."):
            continue

        quantidade += 1

        encontrados = extrair_campos(
            conteudo
        )

        ficha.update(encontrados)

    return ficha, quantidade


# ==========================================
# INTERPRETAÇÃO DOS VALORES
# ==========================================

def identificar_escala(texto):
    valor = normalizar(texto)

    if valor.startswith("escala "):
        valor = valor[7:]

    aliases = {
        "cosmico": "cosmica",
        "mistico": "mistica",
        "mitologico": "mitologica",
        "metahumano": "meta",
        "metahumana": "meta",
        "meta humano": "meta",
        "meta humana": "meta",
    }

    return aliases.get(valor, valor)


def identificar_indole(texto):
    valor = normalizar(texto)

    aliases = {
        "antiheroi": "anti heroi",
        "antiheroina": "anti heroina",
        "anti hero": "anti heroi",
    }

    return aliases.get(valor, valor)


def identificar_genero(texto):
    valor = normalizar(texto)

    aliases = {
        "homem": "masculino",
        "mulher": "feminino",
        "male": "masculino",
        "female": "feminino",
        "nb": "nao binario",
        "nao binarie": "nao binario",
    }

    return aliases.get(valor, valor)


def identificar_nucleo(texto):
    valor = normalizar(texto)

    aliases = {
        "civil": "Civis",
        "civis": "Civis",
        "humano": "Humano",
        "humana": "Humano",
        "mistico": "Místico",
        "mistica": "Místico",
        "metahumano": "Metahumanos",
        "metahumana": "Metahumanos",
        "metahumanos": "Metahumanos",
        "meta humanos": "Metahumanos",
        "lanterna": "Lanternas",
        "lanternas": "Lanternas",
        "cosmico": "Cósmico",
        "cosmica": "Cósmico",
        "mitologico": "Mitológico",
        "mitologica": "Mitológico",
        "bionico": "Biônico",
        "bionica": "Biônico",
        "vip": "Vips",
        "vips": "Vips",
    }

    return aliases.get(valor)


# ==========================================
# CONSULTAR ORIGEM
# ==========================================

def resolver_origem(ficha, escala):
    nome, nucleo_explicito = (
        vagas.interpretar_nome(
            ficha["origem"]
        )
    )

    if not nucleo_explicito:
        nucleo_explicito = identificar_nucleo(
            ficha.get("nucleo", "")
        )

    with vagas.conectar() as db:
        if nucleo_explicito:
            origem, erro = vagas.buscar_origem(
                db,
                nome,
                nucleo_explicito
            )

            if erro:
                return None, erro["descricao"]

            return dict(origem), None

        candidatas = db.execute(
            """
            SELECT *
            FROM origens
            WHERE nome = ? COLLATE NOCASE
            ORDER BY nucleo
            """,
            (nome,)
        ).fetchall()

    if not candidatas:
        return None, (
            f"A origem **{nome}** não foi encontrada "
            "na Central de Origens."
        )

    if len(candidatas) == 1:
        return dict(candidatas[0]), None

    nucleo_sugerido = ESCALA_NUCLEO.get(
        escala
    )

    if nucleo_sugerido:
        correspondentes = [
            origem
            for origem in candidatas
            if origem["nucleo"] == nucleo_sugerido
        ]

        if len(correspondentes) == 1:
            return dict(correspondentes[0]), None

    opcoes = ", ".join(
        origem["nucleo"]
        for origem in candidatas
    )

    return None, (
        f"A origem **{nome}** aparece em "
        f"mais de um núcleo: **{opcoes}**.\n\n"
        "Não consegui identificar o núcleo "
        "com segurança.\n\n"
        "Envie uma nova mensagem com:\n"
        "`Núcleo: nome do núcleo`\n\n"
        "Ou indique no campo Origem:\n"
        f"`Origem: {nome} | {candidatas[0]['nucleo']}`\n\n"
        "Depois use `.setar` novamente."
    )


# ==========================================
# EMBEDS
# ==========================================

def embed_erro(titulo, descricao):
    embed = discord.Embed(
        title=f"⚠️ {titulo}",
        description=descricao,
        color=discord.Color.red()
    )

    embed.set_footer(
        text="DC REBIRTH • SETAGEM"
    )

    return embed


def embed_sucesso(
    membro,
    ficha,
    origem,
    cargos
):
    embed = discord.Embed(
        title="🦇 SETAGEM CONCLUÍDA",
        description=(
            f"{membro.mention}, seu personagem "
            "foi registrado com sucesso!"
        ),
        color=discord.Color.green()
    )

    embed.add_field(
        name="Personagem",
        value=discord.utils.escape_markdown(
            ficha["nome"]
        )[:1024],
        inline=True
    )

    embed.add_field(
        name="Origem",
        value=origem["nome"],
        inline=True
    )

    embed.add_field(
        name="Núcleo",
        value=origem["nucleo"],
        inline=True
    )

    embed.add_field(
        name="Escala",
        value=ficha["escala"],
        inline=True
    )

    embed.add_field(
        name="Índole",
        value=ficha["indole"],
        inline=True
    )

    embed.add_field(
        name="Cargos da setagem",
        value="\n".join(
            cargo.mention
            for cargo in cargos
        )[:1024],
        inline=False
    )

    embed.set_footer(
        text="DC REBIRTH • SETAGEM AUTOMÁTICA"
    )

    return embed


# ==========================================
# COG PRINCIPAL
# ==========================================

class SetagemAutomatica(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.locks = {}

    def obter_lock(self, guild_id, usuario_id):
        chave = (guild_id, usuario_id)

        if chave not in self.locks:
            self.locks[chave] = asyncio.Lock()

        return self.locks[chave]

    async def erro(
        self,
        ctx,
        titulo,
        descricao
    ):
        try:
            await ctx.send(
                embed=embed_erro(
                    titulo,
                    descricao
                ),
                allowed_mentions=(
                    discord.AllowedMentions.none()
                )
            )

        except discord.HTTPException:
            logger.exception(
                "Falha ao enviar erro no tópico %s",
                ctx.channel.id
            )

    # ======================================
    # COMANDO .setar
    # ======================================

    @commands.command(name="setar")
    @commands.guild_only()
    async def setar(self, ctx):

        if not isinstance(
            ctx.channel,
            discord.Thread
        ):
            await self.erro(
                ctx,
                "Local incorreto",
                (
                    "Use `.setar` dentro "
                    "do tópico da sua ficha."
                )
            )
            return

        thread = ctx.channel

        if thread.parent_id != FORUM_SETAGEM:
            await self.erro(
                ctx,
                "Fórum incorreto",
                (
                    "Este comando funciona apenas "
                    "no fórum oficial de fichas."
                )
            )
            return

        if thread.owner_id != ctx.author.id:
            await self.erro(
                ctx,
                "Acesso negado",
                (
                    "Somente o autor do tópico "
                    "pode solicitar a setagem."
                )
            )
            return

        lock = self.obter_lock(
            ctx.guild.id,
            ctx.author.id
        )

        if lock.locked():
            await self.erro(
                ctx,
                "Aguarde",
                (
                    "Sua setagem já está "
                    "sendo processada."
                )
            )
            return

        async with lock:
            async with ctx.typing():
                try:
                    await self.processar(ctx)

                except Exception:
                    logger.exception(
                        "Erro inesperado na setagem: "
                        "guild=%s jogador=%s",
                        ctx.guild.id,
                        ctx.author.id
                    )

                    await self.erro(
                        ctx,
                        "Erro inesperado",
                        (
                            "Não foi possível concluir "
                            "a solicitação.\n\n"
                            "Avise a administração para "
                            "verificar o terminal, "
                            "os cargos e o registro "
                            "de vagas."
                        )
                    )

    # ======================================
    # PROCESSAMENTO
    # ======================================

    async def processar(self, ctx):

        guild = ctx.guild
        thread = ctx.channel
        membro = ctx.author

        # ==================================
        # REGISTRO EXISTENTE
        # ==================================

        registro = vagas.consultar_registro(
            guild.id,
            membro.id
        )

        if registro:
            await self.erro(
                ctx,
                "Personagem já registrado",
                (
                    "Você já possui uma origem "
                    "registrada na Central de Origens.\n\n"
                    "Cada jogador pode ocupar "
                    "apenas uma vaga."
                )
            )
            return

        # ==================================
        # LER HISTÓRICO DO TÓPICO
        # ==================================

        try:
            ficha, quantidade = (
                await ler_ficha_completa(
                    thread,
                    membro.id,
                    ctx.message.id
                )
            )

        except discord.Forbidden:
            await self.erro(
                ctx,
                "Sem permissão",
                (
                    "O bot precisa da permissão "
                    "**Ler Histórico de Mensagens** "
                    "neste fórum."
                )
            )
            return

        except discord.HTTPException:
            logger.exception(
                "Falha ao ler tópico %s",
                thread.id
            )

            await self.erro(
                ctx,
                "Erro de leitura",
                (
                    "Não consegui acessar "
                    "o histórico do tópico."
                )
            )
            return

        logger.info(
            "Ficha: jogador=%s mensagens=%s "
            "campos=%s",
            membro.id,
            quantidade,
            list(ficha.keys())
        )

        # ==================================
        # CAMPOS OBRIGATÓRIOS
        # ==================================

        faltando = [
            nome
            for chave, nome in OBRIGATORIOS.items()
            if not valor_valido(
                ficha.get(chave)
            )
        ]

        if faltando:
            await self.erro(
                ctx,
                "Ficha incompleta",
                (
                    f"Analisei **{quantidade} mensagens** "
                    "suas neste tópico.\n\n"
                    "Não consegui identificar:\n\n"
                    + "\n".join(
                        f"• **{nome}**"
                        for nome in faltando
                    )
                    + "\n\nVocê pode enviar os campos "
                    "faltantes em novas mensagens "
                    "e utilizar `.setar` novamente."
                )
            )
            return

        # ==================================
        # IDENTIFICAR VALORES
        # ==================================

        escala = identificar_escala(
            ficha["escala"]
        )

        indole = identificar_indole(
            ficha["indole"]
        )

        genero = identificar_genero(
            ficha["genero"]
        )

        if escala not in CARGOS_ESCALA:
            await self.erro(
                ctx,
                "Escala não reconhecida",
                (
                    f"Não reconheci a escala "
                    f"**{ficha['escala']}**."
                )
            )
            return

        if indole not in CARGOS_INDOLE:
            await self.erro(
                ctx,
                "Índole não reconhecida",
                (
                    f"Não reconheci a índole "
                    f"**{ficha['indole']}**."
                )
            )
            return

        if genero not in CARGOS_GENERO:
            await self.erro(
                ctx,
                "Gênero não reconhecido",
                (
                    f"Não reconheci o gênero "
                    f"**{ficha['genero']}**."
                )
            )
            return

        # ==================================
        # CONSULTAR ORIGEM
        # ==================================

        origem, problema = resolver_origem(
            ficha,
            escala
        )

        if problema:
            await self.erro(
                ctx,
                "Problema com a origem",
                problema
            )
            return

        if origem["bloqueada"]:
            await self.erro(
                ctx,
                "Origem bloqueada",
                (
                    f"A origem **{origem['nome']}** "
                    "está bloqueada."
                )
            )
            return

        if origem["ocupadas"] >= origem["limite"]:
            await self.erro(
                ctx,
                "Origem lotada",
                (
                    f"A origem **{origem['nome']}** "
                    "não possui vagas disponíveis."
                )
            )
            return

        # ==================================
        # PREPARAR CARGOS
        # ==================================

        ids = [
            CARGOS_ESCALA[escala],
            CARGOS_INDOLE[indole],
            CARGOS_GENERO[genero],
            CARGO_IDENTIDADE,
            CARGO_MAESTRIA,
        ]

        id_nucleo = CARGOS_NUCLEO.get(
            origem["nucleo"]
        )

        if id_nucleo:
            ids.append(id_nucleo)

        # Registrado será adicionado por último.
        ids.append(CARGO_REGISTRADO)

        ids = list(dict.fromkeys(ids))

        cargos = []

        for cargo_id in ids:
            cargo = guild.get_role(cargo_id)

            if cargo is None:
                await self.erro(
                    ctx,
                    "Cargo não encontrado",
                    (
                        "Um cargo necessário não "
                        "foi encontrado no servidor.\n\n"
                        f"ID: `{cargo_id}`"
                    )
                )
                return

            cargos.append(cargo)

        nao_registrado = guild.get_role(
            CARGO_NAO_REGISTRADO
        )

        if nao_registrado is None:
            await self.erro(
                ctx,
                "Cargo não encontrado",
                (
                    "O cargo **Não Registrado** "
                    "não foi encontrado."
                )
            )
            return

        # ==================================
        # VERIFICAR PERMISSÕES DO BOT
        # ==================================

        try:
            bot_membro = guild.me

            if bot_membro is None:
                bot_membro = await guild.fetch_member(
                    self.bot.user.id
                )

        except discord.HTTPException:
            await self.erro(
                ctx,
                "Erro de permissões",
                (
                    "Não consegui consultar "
                    "as permissões do bot."
                )
            )
            return

        if not bot_membro.guild_permissions.manage_roles:
            await self.erro(
                ctx,
                "Permissão insuficiente",
                (
                    "O bot precisa da permissão "
                    "**Gerenciar Cargos**."
                )
            )
            return

        # ==================================
        # HIERARQUIA DOS CARGOS
        # ==================================

        # IMPORTANTE:
        #
        # Não bloqueamos o proprietário
        # nem jogadores com cargos superiores.
        #
        # Para adicionar/remover cargos,
        # verificamos a posição dos cargos
        # envolvidos em relação ao bot.

        for cargo in cargos + [nao_registrado]:
            if (
                cargo.managed
                or cargo >= bot_membro.top_role
            ):
                await self.erro(
                    ctx,
                    "Hierarquia de cargos",
                    (
                        "O bot não consegue gerenciar "
                        f"o cargo **{cargo.name}**.\n\n"
                        "Coloque o cargo do bot "
                        "acima dos cargos de setagem."
                    )
                )
                return

        # ==================================
        # RESERVAR VAGA
        # ==================================

        # A reserva é feita pelo sistema
        # de vagas já existente.
        #
        # A função ocupar_vaga deve verificar
        # novamente bloqueios, limites
        # e registro duplicado.

        reserva = vagas.ocupar_vaga(
            nome=origem["nome"],
            nucleo=origem["nucleo"],
            guild_id=guild.id,
            usuario_id=membro.id,
            responsavel_id=self.bot.user.id
        )

        if not reserva["sucesso"]:
            await self.erro(
                ctx,
                reserva["titulo"],
                reserva["descricao"]
            )
            return

        # ==================================
        # ATRIBUIR CARGOS
        # ==================================

        adicionados = []
        removeu_nao_registrado = False
        ids_anteriores = set()

        try:
            membro = await guild.fetch_member(
                membro.id
            )

            ids_anteriores = {
                cargo.id
                for cargo in membro.roles
            }

            # Adiciona os cargos principais.
            # Registrado fica para o final.

            for cargo in cargos:
                if cargo.id == CARGO_REGISTRADO:
                    continue

                if cargo.id in ids_anteriores:
                    continue

                await membro.add_roles(
                    cargo,
                    reason=(
                        "DC Rebirth - "
                        "Setagem automática"
                    )
                )

                adicionados.append(cargo)

            # Remove Não Registrado.

            if CARGO_NAO_REGISTRADO in ids_anteriores:
                await membro.remove_roles(
                    nao_registrado,
                    reason=(
                        "DC Rebirth - "
                        "Setagem concluída"
                    )
                )

                removeu_nao_registrado = True

            # Registrado é adicionado por último.

            registrado = guild.get_role(
                CARGO_REGISTRADO
            )

            if CARGO_REGISTRADO not in ids_anteriores:
                await membro.add_roles(
                    registrado,
                    reason=(
                        "DC Rebirth - "
                        "Personagem registrado"
                    )
                )

                adicionados.append(registrado)

        except discord.HTTPException:
            logger.exception(
                "Falha na atribuição de cargos: %s",
                membro.id
            )

            # ==================================
            # REVERSÃO DOS CARGOS
            # ==================================

            reversao_ok = True

            for cargo in reversed(adicionados):
                try:
                    await membro.remove_roles(
                        cargo,
                        reason=(
                            "DC Rebirth - "
                            "Reversão de setagem"
                        )
                    )

                except discord.HTTPException:
                    reversao_ok = False

                    logger.exception(
                        "Falha ao reverter cargo %s",
                        cargo.id
                    )

            # Se Não Registrado foi removido,
            # tenta restaurá-lo.

            if removeu_nao_registrado:
                try:
                    await membro.add_roles(
                        nao_registrado,
                        reason=(
                            "DC Rebirth - "
                            "Reversão de setagem"
                        )
                    )

                except discord.HTTPException:
                    reversao_ok = False

                    logger.exception(
                        "Falha ao restaurar "
                        "Não Registrado."
                    )

            # ==================================
            # LIBERAÇÃO DA RESERVA
            # ==================================

            if reversao_ok:
                try:
                    vagas.liberar_registro(
                        guild.id,
                        membro.id,
                        responsavel_id=self.bot.user.id,
                        motivo=(
                            "Falha na setagem automática"
                        ),
                        acao="LIBERACAO_REGISTRO"
                    )

                except Exception:
                    reversao_ok = False

                    logger.exception(
                        "Falha ao liberar reserva "
                        "do jogador %s",
                        membro.id
                    )

            if not reversao_ok:
                logger.error(
                    "ATENÇÃO: reversão incompleta "
                    "para o jogador %s. "
                    "Verificação manual necessária.",
                    membro.id
                )

            await self.erro(
                ctx,
                "Falha na setagem",
                (
                    "O Discord recusou uma alteração "
                    "de cargos.\n\n"
                    + (
                        "O bot tentou reverter "
                        "as alterações. Confira "
                        "a reserva antes de tentar novamente."
                        if reversao_ok
                        else
                        "A reversão não foi concluída. "
                        "Avise a administração para "
                        "conferir os cargos e a vaga."
                    )
                )
            )
            return

        # ==================================
        # SETAGEM CONCLUÍDA
        # ==================================

        logger.info(
            "Setagem concluída: "
            "guild=%s jogador=%s "
            "origem=%s nucleo=%s",
            guild.id,
            membro.id,
            origem["nome"],
            origem["nucleo"]
        )

        try:
            await ctx.send(
                embed=embed_sucesso(
                    membro,
                    ficha,
                    origem,
                    cargos
                ),
                allowed_mentions=(
                    discord.AllowedMentions(
                        users=True,
                        roles=False,
                        everyone=False
                    )
                )
            )

        except discord.HTTPException:
            logger.exception(
                "Setagem concluída, mas falhou "
                "o envio da confirmação."
            )

        # ==================================
        # LOGS
        # ==================================

        cog_vagas = self.bot.get_cog(
            "SistemaVagas"
        )

        if cog_vagas:
            try:
                await cog_vagas.publicar_log(
                    guild.id
                )

            except Exception:
                logger.exception(
                    "Falha ao publicar log "
                    "da setagem."
                )


# ==========================================
# CARREGAMENTO DA EXTENSÃO
# ==========================================

async def setup(bot):
    await bot.add_cog(
        SetagemAutomatica(bot)
    )

    print("[SETAGEM] Sistema carregado.")
    print("[SETAGEM] Comando: .setar")
    print("[SETAGEM] Leitura de tópico inteiro: ATIVA")
    print("[SETAGEM] Moldes personalizados: ATIVOS")
    print("[SETAGEM] Apenas mensagens do autor: ATIVO")
    print("[SETAGEM] Setagem ao criar tópico: DESATIVADA")
    print("[SETAGEM] Proprietário não é bloqueado: ATIVO")
    print("[SETAGEM] Hierarquia dos cargos: VERIFICADA")
    print("[SETAGEM] Integração com vagas.py: ATIVA")
    print("[SETAGEM] Vips sem cargo de núcleo: ATIVO")
    print("[SETAGEM] Especialidades: aguardando IDs")
