from app.repositories.product_repository import ProductRepository


class ProductService:
    @staticmethod
    def calculate_public_price(cost, profit_percentage):
        cost = float(cost)
        profit_percentage = float(profit_percentage)

        if cost < 0:
            raise ValueError(
                "El precio de costo no puede ser negativo."
            )

        if profit_percentage < 0:
            raise ValueError(
                "El porcentaje de ganancia no puede ser negativo."
            )

        return cost * (1 + profit_percentage / 100)
    
    @staticmethod
    def calculate_profit_percentage(cost, public_price):
        cost = float(cost)
        public_price = float(public_price)

        if cost <= 0:
            return 0

        return ((public_price - cost) / cost) * 100

    @staticmethod
    def can_edit_products(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        return bool(
            user.get(
                "permisos",
                {}
            ).get(
                "puede_editar_productos",
                0
            )
        )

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
    def create_product(
        user,
        data
    ):

        if not ProductService.can_edit_products(
            user
        ):
            raise PermissionError(
                "No posee permisos para crear productos."
            )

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
    def validate_stock(
        product_id,
        quantity,
        warehouse_id=None
    ):

        product = ProductService.get_stock_product(
            product_id
        )

        requested = float(quantity)

        stock = 0.0

        if product:

            from app.services.warehouse_service import (
                WarehouseService
            )

            if warehouse_id is None:

                main_warehouse = (
                    WarehouseService.get_main()
                )

                warehouse_id = (
                    main_warehouse["id"]
                )

            stock = WarehouseService.get_stock(
                warehouse_id,
                WarehouseService.ENTITY_PRODUCT,
                product_id
            )

        return {
            "available":
                product is not None
                and requested <= stock,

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
        user,
        product_id,
        data
    ):

        if not ProductService.can_edit_products(
            user
        ):
            raise PermissionError(
                "No posee permisos para modificar productos."
            )

        ProductRepository.update_product(
            product_id,
            data
        )

    @staticmethod
    def can_edit_stock(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        return bool(
            user.get(
                "permisos",
                {}
            ).get(
                "puede_editar_stock",
                0
            )
        )

    @staticmethod
    def set_active(
        user,
        product_id,
        active
    ):

        if not ProductService.can_edit_products(
            user
        ):
            raise PermissionError(
                "No posee permisos para activar o desactivar productos."
            )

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
    def search_sales_products(
        search_text="",
        warehouse_id=None
    ):
        return ProductRepository.search_sales_products(
            search_text,
            warehouse_id
        )
