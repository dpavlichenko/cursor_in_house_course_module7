from flask import request
from flask_restx import Namespace, Resource
from sqlalchemy import or_
from sqlalchemy.orm import selectinload

from app.models import Post
from app.schemas import PostSchema
from app.utils.errors import json_error

ns = Namespace("search", description="Search posts", path="/search")


@ns.route("")
class SearchPosts(Resource):
    @ns.doc(
        params={"q": "Keyword to search in title and body (required, non-empty)"},
        responses={200: "Matching posts", 400: "Missing or empty q"},
    )
    def get(self):
        q = request.args.get("q")
        if q is None or not str(q).strip():
            return json_error(
                "Query parameter q is required and must be non-empty",
                {"q": ["required"]},
                400,
            )
        keyword = str(q).strip()
        pattern = f"%{keyword}%"
        posts = (
            Post.query.options(
                selectinload(Post.author), selectinload(Post.category)
            )
            .filter(or_(Post.title.ilike(pattern), Post.body.ilike(pattern)))
            .order_by(Post.created_at.desc())
            .all()
        )
        schema = PostSchema()
        return [schema.dump(p) for p in posts], 200
