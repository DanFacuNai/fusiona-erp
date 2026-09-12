from app.repositories.product_repository import ProductRepository


class ProductService:

    @staticmethod
    def get_all():
        return ProductRepository.get_all()

    @staticmethod
    def get_by_id(product_id):
        return ProductRepository.get_by_id(product_id)

    @staticmethod
    def update_stock(product_id, stock):
        ProductRepository.update_stock(
            product_id,
            stock
        )
    
    @staticmethod
    def get_units():
        return ProductRepository.get_units()
        
    @staticmethod
    def get_by_code(code):
        return ProductRepository.get_by_code(code)
        
    @staticmethod
    def get_by_barcode(barcode):
        return ProductRepository.get_by_barcode(barcode)
        
    @staticmethod
    def search_similar_name(text):
        return ProductRepository.search_similar_name(text)
        
    @staticmethod
    def create(data):
        return ProductRepository.create(data)
    
    @staticmethod
    def exists_code(code):
        return ProductRepository.exists_code(code)
        
    @staticmethod
    def exists_barcode(barcode):
        return ProductRepository.exists_barcode(barcode)
        
    @staticmethod
    def create_product(data):
        return ProductRepository.create(data)
        
    @staticmethod
    def search_stock(search_text="", mode="Todos"):
        return ProductRepository.search_stock(
            search_text,
            mode
        )

    @staticmethod
    def get_stock_product(product_id):
        return ProductRepository.get_stock_product(
            product_id
        )


    @staticmethod
    def validate_stock(product_id, quantity):

        product = ProductService.get_stock_product(product_id)
        requested = float(quantity)
        stock = float(product["stock"]) if product else 0.0

        return {
            "available": product is not None and requested <= stock,
            "stock": stock,
            "requested": requested
        }
        
    @staticmethod
    def adjust_stock(
        product_id,
        new_stock
    ):
        ProductRepository.adjust_stock(
            product_id,
            new_stock
        )
    
    @staticmethod
    def search_edit(
        search_text="",
        mode="Todos"
    ):
        return ProductRepository.search_edit(
            search_text,
            mode
        )

    @staticmethod
    def get_edit_product(product_id):
        return ProductRepository.get_edit_product(
            product_id
        )

    @staticmethod
    def update_product(
        product_id,
        data
    ):
        ProductRepository.update_product(
            product_id,
            data
        )

    @staticmethod
    def set_active(
        product_id,
        active
    ):
        ProductRepository.set_active(
            product_id,
            active
        )
    
    @staticmethod
    def is_duplicate_code(
        code,
        product_id
    ):
        return ProductRepository.is_duplicate_code(
            code,
            product_id
        )
        
    @staticmethod
    def is_duplicate_barcode(
        barcode,
        product_id
    ):
        return ProductRepository.is_duplicate_barcode(
            barcode,
            product_id
        )
        
    @staticmethod
    def create_review_task(
        task_type,
        title,
        description,
        usuario,
        referencia,
        barcode=None
    ):
        ProductRepository.create_review_task(
            task_type,
            title,
            description,
            usuario,
            referencia,
            barcode
        )
                
    @staticmethod
    def search_sales_products(search_text=""):
        return ProductRepository.search_sales_products(search_text)
