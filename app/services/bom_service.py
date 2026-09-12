from app.repositories.bom_repository import (
    BomRepository
)


class BomService:

    @staticmethod
    def get_products():

        return (
            BomRepository
            .get_products()
        )

    @staticmethod
    def get_raw_materials():

        return (
            BomRepository
            .get_raw_materials()
        )

    @staticmethod
    def get_bom(product_id):

        return (
            BomRepository
            .get_bom(product_id)
        )

    @staticmethod
    def add_component(
        product_id,
        material_id,
        quantity,
        waste,
        notes=""
    ):

        BomRepository.add_component(
            product_id,
            material_id,
            quantity,
            waste,
            notes
        )

    @staticmethod
    def remove_component(
        bom_id
    ):

        BomRepository.remove_component(
            bom_id
        )
    
    @staticmethod
    def get_components(product_id):

        return (
            BomRepository
            .get_components(product_id)
        )
        
    @staticmethod
    def update_component(
        bom_id,
        quantity,
        waste,
        notes=""
    ):

        BomRepository.update_component(
            bom_id,
            quantity,
            waste,
            notes
        )