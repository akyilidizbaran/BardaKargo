from flask import Flask

def create_app():
    app = Flask(__name__)
    
    # Configuration
    import os
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_key')
    
    from . import routes
    app.register_blueprint(routes.bp)

    STATUS_TR = {
        'CREATED': 'Oluşturuldu',
        'ACCEPTED': 'Kabul Edildi',
        'IN_TRANSIT': 'Yolda',
        'AT_HUB': 'Şubede',
        'ARRIVED_HUB': 'Şubeye Ulaştı',
        'OUT_FOR_DELIVERY': 'Dağıtımda',
        'DELIVERED': 'Teslim Edildi',
        'RETURNED': 'İade',
        'CANCELLED': 'İptal'
    }

    @app.template_filter('tr_status')
    def tr_status_filter(value):
        return STATUS_TR.get(value, value)

    @app.template_filter('tr_note')
    def tr_note_filter(value):
        if not value: return ""
        if "Status changed to" in value:
            # Extract status
            parts = value.split(" ")
            status = parts[-1]
            tr = STATUS_TR.get(status, status)
            return f"Durum güncellendi: {tr}"
        return value
    
    # Inject into templates automatically
    @app.context_processor
    def inject_status_map():
        return dict(STATUS_TR=STATUS_TR)
    
    return app
