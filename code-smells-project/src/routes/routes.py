from src.controllers import (
    admin_controller,
    health_controller,
    pedido_controller,
    produto_controller,
    relatorio_controller,
    usuario_controller,
)
from src.middlewares.auth import require_admin


def register_routes(app):
    rule = app.add_url_rule

    rule("/", "index", health_controller.index, methods=["GET"])
    rule("/health", "health_check", health_controller.health_check, methods=["GET"])

    rule("/produtos", "listar_produtos", produto_controller.listar_produtos, methods=["GET"])
    rule("/produtos/busca", "buscar_produtos", produto_controller.buscar_produtos, methods=["GET"])
    rule("/produtos/<int:id>", "buscar_produto", produto_controller.buscar_produto, methods=["GET"])
    rule("/produtos", "criar_produto", produto_controller.criar_produto, methods=["POST"])
    rule("/produtos/<int:id>", "atualizar_produto", produto_controller.atualizar_produto, methods=["PUT"])
    rule("/produtos/<int:id>", "deletar_produto", produto_controller.deletar_produto, methods=["DELETE"])

    rule("/usuarios", "listar_usuarios", usuario_controller.listar_usuarios, methods=["GET"])
    rule("/usuarios/<int:id>", "buscar_usuario", usuario_controller.buscar_usuario, methods=["GET"])
    rule("/usuarios", "criar_usuario", usuario_controller.criar_usuario, methods=["POST"])
    rule("/login", "login", usuario_controller.login, methods=["POST"])

    rule("/pedidos", "criar_pedido", pedido_controller.criar_pedido, methods=["POST"])
    rule("/pedidos", "listar_todos_pedidos", pedido_controller.listar_todos_pedidos, methods=["GET"])
    rule("/pedidos/usuario/<int:usuario_id>", "listar_pedidos_usuario",
         pedido_controller.listar_pedidos_usuario, methods=["GET"])
    rule("/pedidos/<int:pedido_id>/status", "atualizar_status_pedido",
         pedido_controller.atualizar_status_pedido, methods=["PUT"])

    rule("/relatorios/vendas", "relatorio_vendas", relatorio_controller.relatorio_vendas, methods=["GET"])

    rule("/admin/reset-db", "reset_database", require_admin(admin_controller.reset_database), methods=["POST"])
    rule("/admin/query", "executar_query", require_admin(admin_controller.executar_query), methods=["POST"])
