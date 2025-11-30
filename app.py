import json
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
import uuid

app = Flask(__name__, template_folder='templates')
# Chave secreta para gerenciar a sessão (MANDATORY for Flask session usage)
app.secret_key = 'chave_super_secreta_acai' 

# Mock do Menu de Produtos (usado em index.html)
MENU = {
    1: {"nome": "Açaí Tradicional 500ml", "preco": 25.00},
    2: {"nome": "Açaí com Banana e Granola", "preco": 30.00},
    3: {"nome": "Copo de Açaí 300ml", "preco": 18.00},
    4: {"nome": "Suco de Açaí c/ Morango", "preco": 15.00},
}

# -----------------
# Mock de Banco de Dados/Sessão para Usuário (Será substituído por Firestore/Auth)
# Simula o armazenamento do endereço favorito do usuário
USUARIOS = {}
# -----------------


@app.route("/")
def index():
    # Passa o status do login e o menu para a página inicial
    user_id = session.get('user_id')
    user_name = USUARIOS.get(user_id, {}).get('nome', 'Visitante') if user_id else None
    
    # Exibe a quantidade de itens no carrinho no menu
    carrinho_count = sum(item['quantidade'] for item in session.get('carrinho', []))

    return render_template("index.html", menu=MENU, user_name=user_name, carrinho_count=carrinho_count)


# Adicionar ao carrinho (Rota existente)
@app.route("/adicionar_com_quantidade/<int:produto_id>", methods=["POST"])
def adicionar_com_quantidade(produto_id):
    quantidade = int(request.form.get('quantidade', 1))
    
    if produto_id in MENU and quantidade > 0:
        carrinho = session.get('carrinho', [])
        
        # Verifica se o item já está no carrinho
        item_existente = next((item for item in carrinho if item['id'] == produto_id), None)
        
        if item_existente:
            item_existente['quantidade'] += quantidade
        else:
            produto = MENU[produto_id]
            carrinho.append({
                "id": produto_id,
                "nome": produto["nome"],
                "preco_unitario": produto["preco"],
                "quantidade": quantidade,
                "subtotal": produto["preco"] * quantidade
            })
            
        session['carrinho'] = carrinho
        # Recalcula subtotais (embora só a quantidade mude, garante consistência)
        for item in session['carrinho']:
            item['subtotal'] = item['preco_unitario'] * item['quantidade']
            
    return redirect(url_for('index'))


# Rota para ver o carrinho (Rota existente)
@app.route("/carrinho")
def ver_carrinho():
    carrinho = session.get('carrinho', [])
    total = sum(item['subtotal'] for item in carrinho)
    
    # Passa o nome da função correta 'ver_carrinho' para o botão de voltar no pedido.html
    return render_template("carrinho.html", carrinho=carrinho, total=total)


# Rota para limpar o carrinho (Rota existente)
@app.route("/limpar")
def limpar_carrinho():
    session.pop('carrinho', None)
    return redirect(url_for('ver_carrinho'))


# Rota para Finalizar Pedido (GET e POST)
@app.route("/finalizar_pedido", methods=["GET", "POST"])
def finalizar_pedido():
    carrinho = session.get('carrinho', [])
    
    if not carrinho:
        return redirect(url_for('index')) # Redireciona se o carrinho estiver vazio

    total = sum(item['subtotal'] for item in carrinho)
    user_id = session.get('user_id')
    
    if request.method == "POST":
        # Simula o processamento do pedido (após o POST do formulário em pedido.html)
        # 1. Captura novos dados (Endereço e Pagamento Detalhado)
        address = request.form.get('address')
        complement = request.form.get('complement')
        notes = request.form.get('notes')
        payment_method = request.form.get('payment_method')
        
        # Captura detalhes específicos do método de pagamento
        payment_detail = request.form.get('payment_detail') # Valor hidden para Cartão/Dinheiro
        cpf_pix = request.form.get('cpf_pix') # Para PIX
        card_number = request.form.get('card_number') # Para Cartão
        card_expiry = request.form.get('card_expiry') # Para Cartão
        card_cvv = request.form.get('card_cvv') # Para Cartão
        card_name = request.form.get('card_name') # Para Cartão
        
        # Consolida os detalhes de pagamento para salvar no pedido
        detalhes_pagamento = {
            "metodo": payment_method
        }
        
        if payment_method == 'pix':
            detalhes_pagamento['cpf_cnpj'] = cpf_pix
            detalhes_pagamento['chave_pix'] = payment_detail # A chave simulada
        elif payment_method == 'card':
            # NUNCA salvar dados sensíveis em texto claro na vida real. Apenas simulação.
            detalhes_pagamento['numero_simulado'] = card_number[-4:] # Apenas os últimos 4 dígitos
            detalhes_pagamento['validade'] = card_expiry
            detalhes_pagamento['nome'] = card_name
        
        # 2. Prepara o objeto do pedido
        pedido_data = {
            "usuario_id": user_id if user_id else "anonimo",
            "itens": carrinho,
            "total": total,
            "endereco_entrega": f"{address}, {complement}",
            "observacoes": notes,
            "pagamento": detalhes_pagamento, # Usa o novo objeto detalhado
            "status": "Aguardando Confirmação" # Status inicial
        }
        
        # 3. Simula Salvar no "Banco de Dados" (Firestore)
        # Numa aplicação real, você faria o setDoc aqui.
        print(f"Pedido Finalizado e 'Salvo': {json.dumps(pedido_data, indent=2)}")

        # Limpa o carrinho após a finalização
        session.pop('carrinho', None)
        
        # Retorna a mensagem de confirmação
        return render_template("pedido.html", total=total, confirmado=True)
        
    else: # GET
        # Tenta carregar endereço salvo se o usuário estiver logado
        endereco_salvo = None
        if user_id:
            endereco_salvo = USUARIOS.get(user_id, {}).get('endereco_preferido')
        
        # Renderiza a página de checkout com o total e o endereço salvo
        return render_template("pedido.html", total=total, confirmado=False, endereco_salvo=endereco_salvo)


# ------------------------------------
# NOVAS ROTAS DE REGISTRO E PERFIL
# ------------------------------------

@app.route("/registrar", methods=["GET", "POST"])
def registrar():
    if request.method == "POST":
        nome = request.form.get('nome')
        email = request.form.get('email')
        address = request.form.get('address')
        
        # Simula o ID do usuário (Na vida real viria do Firebase Auth)
        new_user_id = str(uuid.uuid4())
        
        # Simula o armazenamento no "Banco de Dados" (Firestore)
        USUARIOS[new_user_id] = {
            'nome': nome,
            'email': email,
            'endereco_preferido': address
        }
        
        # Atribui o novo ID à sessão e "loga" o usuário
        session['user_id'] = new_user_id
        
        # Redireciona para o perfil para mostrar o sucesso
        return redirect(url_for('perfil'))
        
    # GET: Exibe o formulário de registro
    return render_template("registro.html")


@app.route("/perfil")
def perfil():
    user_id = session.get('user_id')
    
    if not user_id:
        return redirect(url_for('registrar')) # Pede para logar/registrar se não tiver ID

    user_data = USUARIOS.get(user_id)
    
    if not user_data:
        # Logout se o ID estiver na sessão, mas não no 'DB' mock
        session.pop('user_id', None)
        return redirect(url_for('registrar'))

    # Exibe o perfil do usuário
    return render_template("perfil.html", user=user_data)


@app.route("/logout")
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))


# Rota que simula o endpoint do chat que está falhando (MOCK)
@app.route("/chat_atendente", methods=["POST"])
def chat_atendente():
    # Simula a falha de conexão com a mensagem mencionada
    # Numa aplicação real, você faria um try/except aqui.
    return jsonify({"resposta": "Parece que a conexão com o Ártico falhou. Tente novamente mais tarde."}), 200

if __name__ == "__main__":
    app.run(debug=True)