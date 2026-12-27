# Banco de dados do jogo: SQLite, um arquivo só (jogo.db),
# sem instalar nada. Guarda os jogadores com login e a
# ficha de cada um como texto JSON — o mesmo dicionário
# que morava na sessão do navegador, só muda o endereço.
import sqlite3


def conectar():
    conexao = sqlite3.connect("jogo.db")
    # row_factory faz cada linha virar dicionário: dá para
    # ler linha["nome"] em vez de linha[1].
    conexao.row_factory = sqlite3.Row
    return conexao


# Cria a tabela se ela ainda não existir. Roda toda vez que
# o jogo liga; o IF NOT EXISTS evita erro na segunda vez.
# O nome é UNIQUE: o banco recusa dois jogadores com o
# mesmo nome, mesmo se o código falhar. A senha é guardada
# criptografada, nunca em texto puro.
def criar_tabelas():
    conexao = conectar()
    conexao.execute("""
        CREATE TABLE IF NOT EXISTS jogadores (
            id INTEGER PRIMARY KEY,
            nome TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            ficha TEXT NOT NULL
        )
    """)
    conexao.commit()
    conexao.close()


# Cria um jogador novo e devolve o id dele. Se o nome já
# existir, o banco recusa pelo UNIQUE e a função devolve
# None. Os ? levam os valores separados do comando: é a
# defesa contra injeção de SQL.
def criar_jogador(nome, senha_criptografada, ficha_json):
    conexao = conectar()
    try:
        cursor = conexao.execute(
            "INSERT INTO jogadores (nome, senha, ficha) VALUES (?, ?, ?)",
            (nome, senha_criptografada, ficha_json),
        )
        conexao.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conexao.close()


# Busca um jogador pelo nome, para o login. Devolve a linha
# como dicionário, ou None se não existir.
def buscar_jogador(nome):
    conexao = conectar()
    linha = conexao.execute(
        "SELECT * FROM jogadores WHERE nome = ?", (nome,)
    ).fetchone()
    conexao.close()
    return linha


# Busca um jogador pelo id, que é o que a sessão guarda
# depois do login.
def buscar_por_id(jogador_id):
    conexao = conectar()
    linha = conexao.execute(
        "SELECT * FROM jogadores WHERE id = ?", (jogador_id,)
    ).fetchone()
    conexao.close()
    return linha


# Grava a ficha nova do jogador, como texto JSON.
def salvar_ficha(jogador_id, ficha_json):
    conexao = conectar()
    conexao.execute(
        "UPDATE jogadores SET ficha = ? WHERE id = ?",
        (ficha_json, jogador_id),
    )
    conexao.commit()
    conexao.close()


# Lista todos os jogadores, para o ranking. A ordenação é
# feita no Python, porque nível e bônus moram dentro do
# JSON da ficha, não em colunas próprias.
def listar_jogadores():
    conexao = conectar()
    linhas = conexao.execute(
        "SELECT nome, ficha FROM jogadores"
    ).fetchall()
    conexao.close()
    return linhas
