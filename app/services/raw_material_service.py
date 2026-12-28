from app.repositories.raw_material_repository import RawMaterialRepository


class RawMaterialService:
    
    @staticmethod
    def can_manage_raw_materials(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        return bool(
            user.get(
                "permisos",
                {}
            ).get(
                "puede_configurar",
                0
            )
        )

    @staticmethod
    def get_all():
        return RawMaterialRepository.get_all()

    @staticmethod
    def get_active():
        return RawMaterialRepository.get_active()

    @staticmethod
    def get_by_id(material_id):
        return RawMaterialRepository.get_by_id(material_id)

    @staticmethod
    def get_by_code(code):
        return RawMaterialRepository.get_by_code(code)

    @staticmethod
    def create(
        user,
        data
    ):
        if not RawMaterialService.can_manage_raw_materials(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar materias primas."
            )

        code = (data.get("codigo") or "").strip()

        if not code:
            raise ValueError(
                "Debe ingresar un código único."
            )

        existing = (
            RawMaterialRepository.get_by_code(
                code
            )
        )

        if existing:
            raise ValueError(
                f"Ya existe una materia prima con código '{code}'."
            )

        material_id = (
            RawMaterialRepository.create(
                data
            )
        )

        stock = float(
            data.get("stock", 0)
        )

        cost = float(
            data.get(
                "costo_ultimo",
                0
            )
        )

        if stock > 0:

            RawMaterialRepository.register_movement(
                material_id=material_id,
                movement_type="ENTRADA",
                quantity=stock,
                stock_before=0,
                stock_after=stock,
                cost=cost,
                reference="ALTA_INICIAL",
                observation="Stock inicial",
                user="SYSTEM"
            )

        return material_id

    @staticmethod
    def update(
        user,
        material_id,
        data
    ):
        if not RawMaterialService.can_manage_raw_materials(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar materias primas."
            )

        code = (data.get("codigo") or "").strip()

        if not code:
            raise ValueError(
                "Debe ingresar un código único."
            )

        existing = RawMaterialRepository.get_by_code(
            code
        )

        if (
            existing and
            existing["id"] != material_id
        ):
            raise ValueError(
                f"Ya existe una materia prima con código '{code}'."
            )

        RawMaterialRepository.update(
            material_id,
            data
        )


    @staticmethod
    def set_active(
        user,
        material_id,
        active
    ):
        if not RawMaterialService.can_manage_raw_materials(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar materias primas."
            )
        RawMaterialRepository.set_active(
            material_id,
            active
        )

    @staticmethod
    def get_movements(material_id):
        return RawMaterialRepository.get_movements(
            material_id
        )

    @staticmethod
    def adjust_stock(
        material_id,
        new_stock,
        user="",
        reference="",
        observation=""
    ):
        if (
            isinstance(user, dict)
            and
            not RawMaterialService.can_manage_raw_materials(
                user
            )
        ):
            raise PermissionError(
                "No posee permisos para modificar stock de materias primas."
            )
        material = (
            RawMaterialRepository.get_by_id(
                material_id
            )
        )

        if not material:
            raise ValueError(
                "La materia prima no existe."
            )

        stock_before = float(
            material["stock"]
        )

        RawMaterialRepository.update_stock(
            material_id,
            new_stock
        )

        RawMaterialRepository.register_movement(
            material_id=material_id,
            movement_type="AJUSTE",
            quantity=new_stock - stock_before,
            stock_before=stock_before,
            stock_after=new_stock,
            cost=material["costo_promedio"],
            reference=reference,
            observation=observation,
            user=user
        )

    @staticmethod
    def increase_stock(
        material_id,
        quantity,
        cost=0,
        user="",
        reference="",
        observation=""
    ):
        if (
            isinstance(user, dict)
            and
            not RawMaterialService.can_manage_raw_materials(
                user
            )
        ):
            raise PermissionError(
                "No posee permisos para modificar stock de materias primas."
            )
        material = (
            RawMaterialRepository.get_by_id(
                material_id
            )
        )

        if not material:
            raise ValueError(
                "La materia prima no existe."
            )

        stock_before = float(
            material["stock"]
        )

        stock_after = (
            stock_before + quantity
        )

        RawMaterialRepository.update_stock(
            material_id,
            stock_after
        )

        RawMaterialRepository.register_movement(
            material_id=material_id,
            movement_type="ENTRADA",
            quantity=quantity,
            stock_before=stock_before,
            stock_after=stock_after,
            cost=cost,
            reference=reference,
            observation=observation,
            user=user
        )

    @staticmethod
    def decrease_stock(
        material_id,
        quantity,
        user="",
        reference="",
        observation=""
    ):
        if (
            isinstance(user, dict)
            and
            not RawMaterialService.can_manage_raw_materials(
                user
            )
        ):
            raise PermissionError(
                "No posee permisos para modificar stock de materias primas."
            )
        material = (
            RawMaterialRepository.get_by_id(
                material_id
            )
        )

        if not material:
            raise ValueError(
                "La materia prima no existe."
            )

        stock_before = float(
            material["stock"]
        )

        if quantity > stock_before:
            raise ValueError(
                "Stock insuficiente."
            )

        stock_after = (
            stock_before - quantity
        )

        RawMaterialRepository.update_stock(
            material_id,
            stock_after
        )

        RawMaterialRepository.register_movement(
            material_id=material_id,
            movement_type="SALIDA",
            quantity=quantity,
            stock_before=stock_before,
            stock_after=stock_after,
            cost=material["costo_promedio"],
            reference=reference,
            observation=observation,
            user=user
        )

    @staticmethod
    def recalculate_average_cost(
        material_id,
        quantity_received,
        unit_cost
    ):
        material = (
            RawMaterialRepository.get_by_id(
                material_id
            )
        )

        if not material:
            return

        current_stock = float(
            material["stock"]
        )

        current_average = float(
            material["costo_promedio"]
        )

        total_old = (
            current_stock *
            current_average
        )

        total_new = (
            quantity_received *
            unit_cost
        )

        stock_result = (
            current_stock +
            quantity_received
        )

        if stock_result <= 0:
            average = unit_cost
        else:
            average = (
                total_old +
                total_new
            ) / stock_result

        RawMaterialRepository.update_costs(
            material_id,
            average,
            unit_cost
        )