from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
import sqlite3
import json
import os


app = Flask(__name__)
app.secret_key = "eclat_joias"

def get_db_connection():
    conn = sqlite3.connect('eclat_joias.db')
    conn.row_factory = sqlite3.Row
    return conn


# ====================================================
# DASHBOARD (index)
# ====================================================

@app.route('/dashboard')
def index():

    conn = get_db_connection()


    # Faturamento total
    faturamento = conn.execute('SELECT SUM(valor_pedido) FROM vendas').fetchone()[0] 
    faturamento = faturamento if faturamento else 0

    # Total de itens vendidos
    quantidade_itens = conn.execute('SELECT SUM(quantidade_itens) FROM vendas').fetchone()[0]
    quantidade_itens = quantidade_itens if quantidade_itens else 0

    # Total em estoque
    total_estoque = conn.execute('SELECT SUM(preco * quantidade) FROM joias').fetchone()[0]
    total_estoque = total_estoque if total_estoque else 0



    conn.close()

    return render_template(
        'dashboard.html',
        faturamento=faturamento,
        quantidade_itens=quantidade_itens,
        total_estoque=total_estoque
    )


# ====================================================
# LOGIN
# ====================================================

@app.route('/')
def login():
    return render_template('login.html')


@app.route('/entrar', methods=['GET', 'POST'])
def entrar():

    login_digitado = request.form['login']
    senha_digitada = request.form['senha']

    conn = get_db_connection()
    user_db = conn.execute('SELECT * FROM usuarios WHERE login=? AND senha=?', (login_digitado, senha_digitada)).fetchone()
    conn.close()

    if user_db and str(user_db['login']) == login_digitado and str(user_db['senha']) == senha_digitada:
        session['usuario'] = user_db['login']
        return redirect(url_for('index'))
    else:
        return redirect(url_for('login'), erro="Login ou senha incorretos!")

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ====================================================
# CADASTRO
# ====================================================

@app.route('/cadastro')
def cadastro():
    return render_template('cadastro.html')

@app.route('/cadastrar', methods=['POST'])
def adicionar_usuario():

    nome = request.form.get('nome')
    login = request.form.get('login')
    senha = request.form.get('senha')

    if not login or not senha:
        flash("Preencha todos os campos")
        return redirect(url_for('cadastro'))

    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO usuarios (nome, login, senha) VALUES (?, ?, ?)', (nome, login, senha))
        conn.commit()
    except sqlite3.IntegrityError:
        flash("Login já existe")
        return redirect(url_for('cadastro'))
    finally:
        conn.close()

    return redirect(url_for('login'))



# ====================================================
# JOIAS
# ====================================================

@app.route('/joias')
def joias():

    conn = get_db_connection()
    lista_joias = conn.execute("SELECT * FROM joias").fetchall()
    conn.close()

    return render_template('joias.html', joias=lista_joias)



# ====================================================
# PRODUTOS
# ====================================================

@app.route('/produtos')
def produtos():

    conn = get_db_connection()
    lista_produtos = conn.execute("SELECT * FROM joias").fetchall()
    conn.close()

    return render_template('produtos.html', produtos=lista_produtos)


#===============================================
@app.route('/produtos/adicionar', methods=['POST'])
def adicionar_produto():

    nome = request.form['nome']
    categoria = request.form['categoria']
    preco = request.form['preco']
    quantidade = request.form['quantidade']

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO joias
        (nome, preco, categoria, quantidade)
        VALUES (?, ?, ?, ?)
    """, (
        nome,
        preco,
        categoria,
        quantidade
    ))

    conn.commit()
    conn.close()

    return redirect('/produtos')



@app.route('/editar_produto/<int:id_joias>')
def editar_produto(id_joias):

    conn = get_db_connection()

    produto = conn.execute(
        "SELECT * FROM joias WHERE id_joias=?",
        (id_joias,)
    ).fetchone()

    conn.close()

    return render_template(
        'editar_produto.html',
        produto=produto
    )
    
@app.route('/atualizar_produto/<int:id_joias>', methods=['POST'])
def atualizar_produto(id_joias):

    nome = request.form['nome']
    categoria = request.form['categoria']
    preco = request.form['preco']
    quantidade = request.form['quantidade']

    conn = get_db_connection()

    conn.execute("""
        UPDATE joias
        SET nome=?,
            categoria=?,
            preco=?,
            quantidade=?
        WHERE id_joias=?
    """, (
        nome,
        categoria,
        preco,
        quantidade,
        id_joias
    ))

    conn.commit()
    conn.close()

    return redirect('/produtos')

@app.route('/excluir_produto/<int:id_joias>')
def excluir_produto(id_joias):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM joias WHERE id_joias=?",
        (id_joias,)
    )

    conn.commit()
    conn.close()

    return redirect('/produtos')

# ====================================================
# CLIENTES
# ====================================================

@app.route('/clientes')
def listar_clientes():

    conn = get_db_connection()
    lista_clientes = conn.execute("SELECT * FROM clientes").fetchall()
    conn.close()

    return render_template('clientes.html', clientes=lista_clientes)


@app.route('/clientes/adicionar', methods=['POST'])
def cadastrar_cliente():
    
    
    nome = request.form['nome']
    telefone = request.form['telefone']
    email = request.form['email']

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO clientes
        (nome, telefone, email)
        VALUES (?, ?, ?)
    """, (
        nome,
        telefone,
        email
    ))

    conn.commit()
    conn.close()

    return redirect('/clientes')




@app.route('/clientes/excluir/<int:id_cliente>', methods=['POST'])
def excluir_cliente(id_cliente):

    conn = get_db_connection()
    conn.execute(
        "DELETE FROM clientes WHERE id_cliente=?",
        (id_cliente,)
    )
    conn.commit()
    conn.close()

    return redirect('/clientes')


# ====================================================
# VENDAS
# ====================================================

@app.route('/vendas')
def listar_vendas():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM clientes")
    clientes = cursor.fetchall()

    cursor.execute("SELECT * FROM joias")
    produtos = cursor.fetchall()

    conn.close()

    return render_template(
        'vendas.html',
        clientes=clientes,
        produtos=produtos
    )


@app.route('/registrar_venda', methods=['POST'])
def registrar_venda():

    produto = request.form['produto']
    quantidade_itens = request.form['quantidade_itens']
    data = request.form['data']
    valor_pedido = request.form['valor_pedido']

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO vendas
        (quantidade_itens, produto, data, valor_pedido)
        VALUES (?, ?, ?, ?)
    """, (
        quantidade_itens,
        produto,
        data,
        valor_pedido
    ))

    conn.commit()
    conn.close()

    return redirect('/vendas')

# ==========================
# ESTOQUE
# ==========================

@app.route('/estoque')
def estoque():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM joias
        ORDER BY quantidade ASC
    """)

    produtos = cursor.fetchall()

    conn.close()

    return render_template(
        'estoque.html',
        produtos=produtos
    )


if __name__ == "__main__":
    app.run(debug=True)