from flask_restx import Namespace, Resource

from app.models import Category
from app.schemas import CategorySchema

ns = Namespace("categories", description="Categories", path="/categories")


@ns.route("")
class CategoryList(Resource):
    @ns.doc(responses={200: "All categories"})
    def get(self):
        rows = Category.query.order_by(Category.name.asc()).all()
        return [CategorySchema().dump(c) for c in rows], 200
