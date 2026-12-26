from flask import Flask, render_template, request, session, redirect
import os
import random

app = Flask(__name__)
app.secret_key = os.environ.get("CHAVE_SESSAO", "troque-esta-chave")


class Personagem:
    pass
