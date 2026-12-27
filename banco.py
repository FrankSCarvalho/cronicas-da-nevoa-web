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
