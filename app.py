from flask import Flask, render_template, request, session, redirect, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import os
import inspect
import random
import json
import banco

app = Flask(__name__)
app.secret_key = os.environ.get("CHAVE_SESSAO", "troque-esta-chave")

# O progresso mora no banco, não mais no navegador. A
# sessão guarda só o id do jogador logado; a ficha é
# carregada do banco e gravada de volta a cada mudança.
banco.criar_tabelas()


def carregar_personagem():
    jogador_id = session.get("jogador_id")
    if not jogador_id:
        return None
    jogador = banco.buscar_por_id(jogador_id)
    if not jogador:
        return None
    return Personagem.do_dicionario(json.loads(jogador["ficha"]))


def gravar_personagem(personagem):
    banco.salvar_ficha(session["jogador_id"],
                       json.dumps(personagem.para_dicionario()))


# A classe é a forma: descreve como um personagem é feito.
# Ela sozinha não é nenhum personagem de verdade.
class Personagem:
    # O __init__ é o nascimento do personagem: roda sozinho
    # quando um objeto novo é criado, e preenche a ficha dele.
    # Os valores depois do sinal de igual são os valores padrão:
    # se ninguém informar, o personagem nasce com esses números.
    # nivel e monstro são posições na lista NIVEIS, e lista
    # em Python começa na posição zero: NIVEIS[0] é o nível 1
    # e monstro=0 é o primeiro monstro dele.
    # vida_maxima é o teto da vida: morrer e voltar significa
    # vida = vida_maxima. Comprar vida com moedas sobe o teto.
    def __init__(self, nome, vida=100, mana=50, ataque=10, defesa=5,
                 ouro=0, xp=0, vida_maxima=100, moedas=0, nivel=0,
                 monstro=0, compras_ataque=0, compras_defesa=0,
                 compras_vida_maxima=0,
                 bonus_ataque=0, bonus_defesa=0, bonus_vida=0,
                 bonus_moedas=0, meta_ataque=0, meta_defesa=0,
                 meta_vida=0, tentativas=1, recorde_nivel=1):
        # Atributo é uma característica guardada no objeto.
        # O self quer dizer "este personagem aqui": é ele que
        # separa a ficha de um jogador da ficha do outro.
        self.nome = nome
        self.vida = vida
        self.mana = mana
        self.ataque = ataque
        self.defesa = defesa
        self.ouro = ouro
        self.xp = xp
        self.vida_maxima = vida_maxima
        self.moedas = moedas
        self.nivel = nivel
        self.monstro = monstro
        # Quantas vezes cada atributo já foi comprado: é o
        # que faz o preço subir a cada compra.
        self.compras_ataque = compras_ataque
        self.compras_defesa = compras_defesa
        self.compras_vida_maxima = compras_vida_maxima
        # Reboot: pontos para distribuir e bônus permanentes.
        # Sobrevivem ao reboot; o resto da ficha zera.
        self.bonus_ataque = bonus_ataque
        self.bonus_defesa = bonus_defesa
        self.bonus_vida = bonus_vida
        self.bonus_moedas = bonus_moedas
        # Metas de compra automática. Zero é desligado;
        # sobrevivem ao reboot, junto com os bônus.
        self.meta_ataque = meta_ataque
        self.meta_defesa = meta_defesa
        self.meta_vida = meta_vida
        # Tentativas na fase atual: entrar no nível já é a
        # primeira; morrer sobe, passar de nível volta a 1.
        self.tentativas = tentativas
        # Recorde: o nível mais alto já alcançado. Só sobe,
        # nunca desce, e sobrevive ao renascer.
        self.recorde_nivel = recorde_nivel

    # Totais: atributo comprado + bônus permanente do
    # reboot. A soma mora num lugar só; se entrar uma fonte
    # nova, como equipamento, muda só aqui.
    def ataque_total(self):
        return self.ataque + self.bonus_ataque

    def defesa_total(self):
        return self.defesa + self.bonus_defesa

    def vida_maxima_total(self):
        return self.vida_maxima + self.bonus_vida * 10

    # Método é uma ação que o personagem sabe fazer.
    # Atributo é o que ele tem; método é o que ele faz.
    # O return devolve o texto para quem chamou, porque no
    # navegador quem mostra é a página, não o print.
    def receber_dano(self, dano):
        # Jeito curto de escrever self.vida = self.vida - dano.
        self.vida -= dano
        return f"{self.nome} recebe {dano} de dano."

    # A comparação já é a resposta: verdadeiro se a vida
    # está acima de zero, falso se chegou a zero ou menos.
    def esta_vivo(self):
        return self.vida > 0

    # A sessão é a mochila de cada navegador: o que entra nela
    # volta no próximo clique. Mas ela só guarda dados simples,
    # como texto, número, lista e dicionário. Não guarda objeto
    # de classe. Por isso o personagem vira dicionário para
    # entrar na mochila, com a ficha inteira.
    def para_dicionario(self):
        return {
            "nome": self.nome,
            "vida": self.vida,
            "mana": self.mana,
            "ataque": self.ataque,
            "defesa": self.defesa,
            "ouro": self.ouro,
            "xp": self.xp,
            "vida_maxima": self.vida_maxima,
            "moedas": self.moedas,
            "nivel": self.nivel,
            "monstro": self.monstro,
            "compras_ataque": self.compras_ataque,
            "compras_defesa": self.compras_defesa,
            "compras_vida_maxima": self.compras_vida_maxima,
            "bonus_ataque": self.bonus_ataque,
            "bonus_defesa": self.bonus_defesa,
            "bonus_vida": self.bonus_vida,
            "bonus_moedas": self.bonus_moedas,
            "meta_ataque": self.meta_ataque,
            "meta_defesa": self.meta_defesa,
            "meta_vida": self.meta_vida,
            "tentativas": self.tentativas,
            "recorde_nivel": self.recorde_nivel,
        }

    # Caminho inverso: recebe o dicionário que saiu da mochila
    # e cria um personagem de verdade a partir dele.
    # O @classmethod avisa que o método pertence à classe, não
    # a um personagem específico, porque ele cria um novo.
    # O **dados espalha cada chave do dicionário como argumento
    # do __init__: nome vai para nome, vida para vida, e assim
    # por diante.
    # A ficha pode ser de uma versão antiga do jogo: campo que
    # não existe mais é ignorado, e campo novo que ela não tem
    # entra com o valor padrão do __init__. Assim, nenhuma
    # ficha antiga quebra o jogo.
    @classmethod
    def do_dicionario(cls, dados):
        campos = inspect.signature(cls.__init__).parameters
        limpos = {nome: valor for nome, valor in dados.items()
                  if nome in campos}
        return cls(**limpos)


# O inimigo é outra forma, parecida com a do personagem, mas
# mais simples: sem mana, ouro nem experiência.
# Cada encontro cria um inimigo novo a partir desta forma,
# com vida cheia. Reaproveitar um objeto só faria o inimigo
# morto voltar morto no encontro seguinte.
class Inimigo:
    # Sem valores padrão: cada inimigo nasce com os números
    # dele, informados na criação.
    def __init__(self, nome, vida, ataque, defesa):
        self.nome = nome
        self.vida = vida
        self.ataque = ataque
        self.defesa = defesa

    def receber_dano(self, dano):
        self.vida -= dano
        return f"{self.nome} recebe {dano} de dano."

    def esta_vivo(self):
        return self.vida > 0


# Tabela de níveis do jogo idle: cada nível é uma lista de
# dez monstros variados e um chefão no fim, na ordem da
# luta, sem sorteio. Cada monstro carrega as moedas que
# paga ao morrer: dificuldade e recompensa sobem juntas.
# Morrer para qualquer monstro volta para o começo do
# nível, com vida cheia, para ganhar moedas e melhorar.
NIVEIS = [
    # Nível 1
    [
        {"nome": "Rato da Névoa", "imagem": "rato-da-nevoa.webp", "vida": 20, "ataque": 4, "defesa": 1, "moedas": 5},
        {"nome": "Morcego Cego", "imagem": "morcego-cego.webp", "vida": 24, "ataque": 5, "defesa": 1, "moedas": 6},
        {"nome": "Goblin", "imagem": "goblin.webp", "vida": 30, "ataque": 5, "defesa": 3, "moedas": 8},
        {"nome": "Lobo", "imagem": "lobo.webp", "vida": 36, "ataque": 6, "defesa": 3, "moedas": 10},
        {"nome": "Aranha da Trilha", "imagem": "aranha-da-trilha.webp", "vida": 40, "ataque": 7, "defesa": 2, "moedas": 12},
        {"nome": "Bandido", "imagem": "bandido.webp", "vida": 48, "ataque": 8, "defesa": 4, "moedas": 15},
        {"nome": "Esqueleto", "imagem": "esqueleto.webp", "vida": 55, "ataque": 9, "defesa": 4, "moedas": 18},
        {"nome": "Orc", "imagem": "orc.webp", "vida": 65, "ataque": 10, "defesa": 5, "moedas": 22},
        {"nome": "Troll Jovem", "imagem": "troll-jovem.webp", "vida": 78, "ataque": 12, "defesa": 6, "moedas": 28},
        {"nome": "Guardião da Ponte", "imagem": "guardiao-da-ponte.webp", "vida": 90, "ataque": 13, "defesa": 7, "moedas": 35},
        {"nome": "Chefão: Ogro da Névoa", "imagem": "ogro-da-nevoa.webp", "vida": 130, "ataque": 16, "defesa": 8, "moedas": 80},
    ],
]


# Os próximos níveis nascem de fórmula, não de tabela
# escrita na mão: cada nível multiplica os números do
# nível 1 por 1,6 de novo. Dificuldade e moedas sobem
# juntas, em crescimento composto, como juros.
def gerar_nivel(nivel):
    base = NIVEIS[0]
    fator = 1.6 ** nivel
    monstros = []
    for receita in base:
        monstros.append({
            "nome": receita["nome"],
            "imagem": receita["imagem"],
            "vida": int(receita["vida"] * fator),
            "ataque": int(receita["ataque"] * fator),
            "defesa": int(receita["defesa"] * fator),
            "moedas": int(receita["moedas"] * fator),
        })
    return monstros


# Rota é um endereço do site ligado a uma função: quando o
# jogador abre o endereço, o Flask chama a função, e o que
# ela devolve é o que aparece na tela.
# A rota inicial é o login: aceita GET, quando o jogador só
# abre a página, e POST, quando ele envia nome e senha para
# entrar ou criar conta.
@app.route("/", methods=["GET", "POST"])
def inicio():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        senha = request.form.get("senha", "")
        acao = request.form.get("acao")
        if not nome or not senha:
            return render_template("inicio.html",
                                   erro="Preencha nome e senha.")
        if acao == "criar":
            # Conta nova nasce com ficha zerada. A senha entra
            # embaralhada pelo hash, nunca em texto puro.
            ficha = Personagem(nome).para_dicionario()
            jogador_id = banco.criar_jogador(
                nome, generate_password_hash(senha), json.dumps(ficha))
            if jogador_id is None:
                return render_template("inicio.html",
                                       erro="Esse nome já existe.")
        else:
            jogador = banco.buscar_jogador(nome)
            # Erro genérico: não dizer se foi o nome ou a
            # senha entrega menos para quem ataca.
            if not jogador or not check_password_hash(jogador["senha"], senha):
                return render_template("inicio.html",
                                       erro="Nome ou senha errados.")
            jogador_id = jogador["id"]
        # A sessão guarda só quem está logado.
        session.clear()
        session["jogador_id"] = jogador_id
        return redirect("/jogo")
    # Só abriu a página: mostra o formulário de login.
    return render_template("inicio.html")


# Página do jogo: carrega a ficha do banco e reconstrói o
# personagem de verdade para mostrar.
@app.route("/jogo")
def jogo():
    personagem = carregar_personagem()
    # Quem chega sem login volta para o início.
    if not personagem:
        return redirect("/")
    # Entrega o personagem ao template, para a página exibir
    # nome, vida, mana e o resto da ficha.
    # Entrega também o inimigo, como dicionário mesmo: para
    # só mostrar na página, o dicionário basta. Sem encontro
    # ainda, o get devolve None.
    return render_template(
        "jogo.html",
        personagem=personagem,
        inimigo=session.get("inimigo"),
    )


# O coração do idle: resolve um segundo de combate.
# Quem chama é o relógio em JavaScript da página, a cada
# segundo. A resposta vai em JSON, com a ficha nova, o
# inimigo como ficou e a mensagem do turno, para a página
# atualizar a tela sem recarregar.
@app.route("/turno", methods=["POST"])
def turno():
    personagem = carregar_personagem()
    if not personagem:
        return jsonify({"erro": "sem personagem"}), 400
    compra_automatica(personagem)
    dados_inimigo = session.get("inimigo")
    dano_no_inimigo = 0
    moedas_ganhas = 0
    moedas_padrao = 0
    dano_no_personagem = 0
    if not dados_inimigo:
        # Sem inimigo na mochila: nasce o monstro da vez, o
        # próximo da fila do nível, sem sorteio.
        receita = gerar_nivel(personagem.nivel)[personagem.monstro]
        inimigo = Inimigo(receita["nome"], receita["vida"],
                          receita["ataque"], receita["defesa"])
        mensagem = f"Um {inimigo.nome} surge da névoa!"
    else:
        # O dicionário da mochila tem vida_maxima a mais que
        # o __init__ do Inimigo aceita; ela fica de fora na
        # reconstrução e só serve para a barra da página.
        inimigo = Inimigo(dados_inimigo["nome"], dados_inimigo["vida"],
                          dados_inimigo["ataque"], dados_inimigo["defesa"])
        # Dano é ataque menos defesa, com mínimo de 1 para a
        # luta nunca travar.
        dano = max(1, personagem.ataque_total() - inimigo.defesa)
        dano_no_inimigo = dano
        inimigo.receber_dano(dano)
        mensagem = f"{personagem.nome} causa {dano} de dano em {inimigo.nome}."
        if inimigo.esta_vivo():
            # Defesa que cobre o ataque zera o dano: o golpe
            # é defendido. O dano do personagem mantém o
            # mínimo de 1, para a luta nunca travar.
            dano_inimigo = max(0, inimigo.ataque - personagem.defesa_total())
            if dano_inimigo > 0:
                dano_no_personagem = dano_inimigo
                personagem.receber_dano(dano_inimigo)
                mensagem += f" {inimigo.nome} revida com {dano_inimigo}."
            else:
                mensagem += f" {personagem.nome} defendeu o ataque!"
        else:
            # Monstro caiu: moedas entram e o próximo da fila
            # assume. Se era o chefão, o último da lista, sobe
            # o nível. Sempre existe próximo nível, porque a
            # fórmula gera qualquer um.
            receita = gerar_nivel(personagem.nivel)[personagem.monstro]
            # Bônus de moedas do reboot: +10% por ponto, para
            # sempre. Porcentagem acompanha o crescimento do
            # jogo; o int corta a fração.
            moedas_padrao = receita["moedas"]
            moedas_ganhas = int(moedas_padrao * (1 + personagem.bonus_moedas * 0.10))
            personagem.moedas += moedas_ganhas
            mensagem = f"{inimigo.nome} caiu! +{moedas_ganhas} moedas."
            personagem.monstro += 1
            if personagem.monstro >= len(gerar_nivel(personagem.nivel)):
                personagem.monstro = 0
                personagem.nivel += 1
                personagem.tentativas = 1
                personagem.recorde_nivel = max(
                    personagem.recorde_nivel, personagem.nivel + 1)
                # Venceu o chefão: entra no nível seguinte com
                # a vida restaurada, igual a quando morre e
                # volta ao começo do nível.
                personagem.vida = personagem.vida_maxima_total()
                mensagem += " Nível completo! Vida restaurada."
            session.pop("inimigo", None)
            gravar_personagem(personagem)
            return jsonify({
                "personagem": personagem.para_dicionario(),
                "inimigo": None,
                "mensagem": mensagem,
                "precos": precos_atuais(personagem),
                "dano_no_inimigo": dano_no_inimigo,
            "moedas_ganhas": moedas_ganhas,
            "moedas_padrao": moedas_padrao,
                "dano_no_personagem": dano_no_personagem,
                "pontos_reboot_agora": pontos_do_reboot(personagem.nivel),
            })
    if not personagem.esta_vivo():
        # Morreu: volta ao começo do nível, com vida cheia,
        # mantendo as moedas ganhas. É o farm do idle.
        mensagem = f"{personagem.nome} caiu! Volta ao começo do nível."
        personagem.vida = personagem.vida_maxima_total()
        personagem.monstro = 0
        personagem.tentativas += 1
        session.pop("inimigo", None)
        gravar_personagem(personagem)
        return jsonify({
            "personagem": personagem.para_dicionario(),
            "inimigo": None,
            "mensagem": mensagem,
            "precos": precos_atuais(personagem),
            "dano_no_inimigo": dano_no_inimigo,
            "moedas_ganhas": moedas_ganhas,
            "moedas_padrao": moedas_padrao,
            "dano_no_personagem": dano_no_personagem,
            "pontos_reboot_agora": pontos_do_reboot(personagem.nivel),
        })
    receita_atual = gerar_nivel(personagem.nivel)[personagem.monstro]
    session["inimigo"] = {
        "nome": inimigo.nome,
        "imagem": receita_atual["imagem"],
        "vida": inimigo.vida,
        # A vida máxima vai junto para a página calcular a
        # porcentagem da barra de vida do inimigo.
        "vida_maxima": dados_inimigo["vida_maxima"] if dados_inimigo else inimigo.vida,
        "ataque": inimigo.ataque,
        "defesa": inimigo.defesa,
    }
    gravar_personagem(personagem)
    return jsonify({
        "personagem": personagem.para_dicionario(),
        "inimigo": session["inimigo"],
        "mensagem": mensagem,
        "precos": precos_atuais(personagem),
        "dano_no_inimigo": dano_no_inimigo,
        "moedas_ganhas": moedas_ganhas,
        "moedas_padrao": moedas_padrao,
        "dano_no_personagem": dano_no_personagem,
        "pontos_reboot_agora": pontos_do_reboot(personagem.nivel),
    })


# Loja de atributos: quem manda no preço é o servidor, nesta
# tabela. O navegador só pede a compra; a rota confere as
# moedas e cobra o preço daqui.
PRECOS = {"ataque": 20, "defesa": 20, "vida_maxima": 20}


# O preço sobe 15% a cada compra do mesmo atributo, em
# crescimento composto: 20, 23, 26, 30... É o que mantém o
# farm necessário nos níveis altos.
def preco(atributo, compras):
    return int(PRECOS[atributo] * (1.15 ** compras))


def precos_atuais(personagem):
    return {
        "ataque": preco("ataque", personagem.compras_ataque),
        "defesa": preco("defesa", personagem.compras_defesa),
        "vida_maxima": preco("vida_maxima", personagem.compras_vida_maxima),
    }


# O nome do atributo vem no próprio endereço:
# /comprar/ataque, /comprar/defesa, /comprar/vida_maxima.
# Uma rota só cuida das três compras.
@app.route("/comprar/<atributo>", methods=["POST"])
def comprar(atributo):
    personagem = carregar_personagem()
    dados = personagem.para_dicionario() if personagem else None
    if not dados or atributo not in PRECOS:
        return jsonify({"erro": "compra inválida"}), 400
    personagem = Personagem.do_dicionario(dados)
    contador = "compras_" + atributo
    if personagem.moedas < preco(atributo, getattr(personagem, contador)):
        return jsonify({"erro": "moedas insuficientes"}), 400
    aplicar_compra(personagem, atributo)
    gravar_personagem(personagem)
    return jsonify({"personagem": personagem.para_dicionario()})


# A compra em si, num lugar só: a rota da loja e a compra
# automática usam a mesma. Cobra o preço, sobe o contador
# e o atributo.
def aplicar_compra(personagem, atributo):
    contador = "compras_" + atributo
    personagem.moedas -= preco(atributo, getattr(personagem, contador))
    # O setattr grava o valor novo no atributo de nome
    # variável: é o par do getattr.
    setattr(personagem, contador, getattr(personagem, contador) + 1)
    if atributo == "ataque":
        personagem.ataque += 1
    elif atributo == "defesa":
        personagem.defesa += 1
    else:
        # Comprar vida sobe o teto e a vida atual junto, para
        # valer na hora, no meio da luta.
        personagem.vida_maxima += 10
        personagem.vida += 10


# Compra automática: enquanto houver atributo abaixo da
# meta com preço cabendo nas moedas, compra o mais barato
# e recalcula. Roda no começo de cada turno.
def compra_automatica(personagem):
    while True:
        candidatos = []
        for atributo, meta, compras in (
            ("ataque", personagem.meta_ataque, personagem.compras_ataque),
            ("defesa", personagem.meta_defesa, personagem.compras_defesa),
            ("vida_maxima", personagem.meta_vida, personagem.compras_vida_maxima),
        ):
            if compras < meta:
                preco_atual = preco(atributo, compras)
                if personagem.moedas >= preco_atual:
                    candidatos.append((preco_atual, atributo))
        if not candidatos:
            return
        _, atributo = min(candidatos)
        aplicar_compra(personagem, atributo)


# Meta de compra automática por atributo. O número vem
# dentro do pedido, em JSON, e mora na ficha: quem compra
# é o servidor, a cada turno.
@app.route("/meta/<atributo>", methods=["POST"])
def meta(atributo):
    personagem = carregar_personagem()
    dados = personagem.para_dicionario() if personagem else None
    if not dados or atributo not in ("ataque", "defesa", "vida"):
        return jsonify({"erro": "meta inválida"}), 400
    personagem = Personagem.do_dicionario(dados)
    valor = request.get_json().get("meta", 0)
    campo = "meta_" + atributo
    setattr(personagem, campo, max(0, int(valor)))
    gravar_personagem(personagem)
    return jsonify({"personagem": personagem.para_dicionario()})


# Pontos do reboot pelos níveis completados na jornada:
# soma de 1 até o nível. Completou 1 nível, 1 ponto;
# chegou ao nível 3 da tela, 3 pontos; nível 5, 10 pontos.
# Quanto mais longe, mais rende rebootar.
def pontos_do_reboot(nivel):
    return nivel * (nivel + 1) // 2


# Renascer: reinicia do zero e os pontos da fórmula viram
# +1 em cada atributo, distribuídos automaticamente pelo
# jogo. Nasce um personagem novo carregando só nome, bônus
# e metas do antigo: o que não foi copiado, zerou,
# inclusive equipamentos quando existirem.
@app.route("/reboot", methods=["POST"])
def reboot():
    personagem = carregar_personagem()
    dados = personagem.para_dicionario() if personagem else None
    if not dados:
        return jsonify({"erro": "sem personagem"}), 400
    personagem = Personagem.do_dicionario(dados)
    ganhos = pontos_do_reboot(personagem.nivel)
    novo = Personagem(
        personagem.nome,
        bonus_ataque=personagem.bonus_ataque + ganhos,
        bonus_defesa=personagem.bonus_defesa + ganhos,
        bonus_vida=personagem.bonus_vida + ganhos,
        bonus_moedas=personagem.bonus_moedas + ganhos,
        meta_ataque=personagem.meta_ataque,
        meta_defesa=personagem.meta_defesa,
        meta_vida=personagem.meta_vida,
        recorde_nivel=personagem.recorde_nivel,
    )
    novo.vida = novo.vida_maxima_total()
    session.pop("inimigo", None)
    gravar_personagem(novo)
    return jsonify({"personagem": novo.para_dicionario(),
                    "pontos_ganhos": ganhos})


# Ranking entre jogadores, em duas listas: por nível
# alcançado na jornada atual e por força permanente, que é
# a soma dos quatro bônus de renascimento. A ficha é JSON,
# então a ordenação acontece aqui, com sorted.
@app.route("/ranking")
def ranking():
    jogadores = []
    for linha in banco.listar_jogadores():
        ficha = json.loads(linha["ficha"])
        jogadores.append({
            "nome": linha["nome"],
            "nivel": ficha.get("nivel", 0) + 1,
            "recorde": ficha.get("recorde_nivel", 1),
            # Média dos quatro bônus: número menor na
            # vitrine, mesma ordem no ranking.
            "forca": (ficha.get("bonus_ataque", 0)
                      + ficha.get("bonus_defesa", 0)
                      + ficha.get("bonus_vida", 0)
                      + ficha.get("bonus_moedas", 0)) // 4,
        })
    por_nivel = sorted(jogadores, key=lambda j: j["nivel"], reverse=True)
    por_forca = sorted(jogadores, key=lambda j: j["forca"], reverse=True)
    return render_template("ranking.html",
                           por_nivel=por_nivel, por_forca=por_forca)


# Sair da conta: esvazia a sessão e volta para o login.
# A ficha continua guardada no banco, esperando o próximo
# login do jogador.
@app.route("/recomecar", methods=["POST"])
def recomecar():
    session.clear()
    return redirect("/")


# Liga o servidor de teste do Flask só quando este arquivo é
# executado diretamente, com python app.py. Se outro arquivo
# importar o app.py, este trecho não roda.
# debug=True recarrega sozinho quando o código muda e mostra
# o erro detalhado na página. Em produção, debug fica
# desligado: quem liga o jogo é o serviço do servidor.
if __name__ == "__main__":
    app.run(debug=True)
