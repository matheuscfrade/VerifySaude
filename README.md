# VerifySaúde

Aplicação web do IFMG para comprovação anual de quitação de plano de saúde e cálculo de acertos (reposição ao erário).

Sistema independente, no estilo do SUAP (Django modular, multicampi).

## Como rodar

A primeira execução cria um banco vazio. Não há usuários, declarações nem folha importada.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Acesse http://127.0.0.1:8000/conta/entrar/

Depois, no sistema:

1. Cadastre campus, tipos de usuário e usuários (Cadastros).
2. Abra o exercício em Cadastros → Exercícios.
3. Carregue as tabelas per capita oficiais, se ainda não existirem.
4. Importe a folha (admin), se for usar valores recebidos no cálculo.

## Fluxo

1. **Servidor** preenche a declaração (plano + mensalidades + anexos) e submete.
2. **GP** confere mês a mês na fila, devolve ou encerra a conferência.
3. **GP** calcula. O motor compara mensalidade × per capita tabelado × valor recebido na folha.
4. **GP** emite o parecer (**Aprovado** ou **Reposição ao erário**).

## Importação da folha

Somente folha (remuneração e per capita recebido). Usuários entram pelo cadastro.

- **Folha:** `siape, competencia, remuneracao, per_capita_recebido, nome`

## Exercício

O administrador abre o período. A sugestão de ano é o **ano civil corrente − 1**.
