from flask import current_app, request
from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource, fields
from marshmallow import ValidationError

from app.extensions import db
from app.models import Category, Comment, Post
from app.schemas import (
    CommentCreateSchema,
    CommentSchema,
    PostCreateUpdateSchema,
    PostSchema,
)
from app.utils.auth import current_user_id
from app.utils.errors import json_error
from app.utils.pagination import paginated_response

ns = Namespace("posts", description="Posts and comments", path="/posts")

post_body = ns.model(
    "PostBody",
    {
        "title": fields.String(required=True),
        "body": fields.String(required=True),
        "category_id": fields.Integer(allow_null=True, description="Optional category id"),
    },
)

comment_body = ns.model(
    "CommentBody",
    {"content": fields.String(required=True, description="Comment text (max 5000 chars)")},
)


def _serialize_post(post: Post):
    return PostSchema().dump(post)


def _serialize_comment(c: Comment):
    return CommentSchema().dump(c)


@ns.route("")
class PostList(Resource):
    @ns.doc(
        params={
            "page": "Page number (default 1)",
            "category_id": "Filter by category id (optional)",
        },
        responses={200: "Paginated posts (20 per page)"},
    )
    def get(self):
        page = request.args.get("page", default=1, type=int)
        if page < 1:
            return json_error("Invalid page", {"page": ["must be >= 1"]}, 400)
        category_id = request.args.get("category_id", type=int)

        q = Post.query.order_by(Post.created_at.desc())
        if category_id is not None:
            q = q.filter(Post.category_id == category_id)

        per_page = current_app.config["POSTS_PER_PAGE"]
        pagination = q.paginate(page=page, per_page=per_page, error_out=False)
        return paginated_response(pagination, _serialize_post), 200

    @ns.doc(security="Bearer")
    @jwt_required()
    @ns.expect(post_body, validate=False)
    @ns.doc(
        responses={
            201: "Created",
            401: "Unauthorized",
            422: "Validation error",
        }
    )
    def post(self):
        try:
            data = PostCreateUpdateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return json_error("Validation error", err.messages, 422)

        if data.get("category_id") is not None:
            if not db.session.get(Category, data["category_id"]):
                return json_error(
                    "Invalid category",
                    {"category_id": ["category does not exist"]},
                    400,
                )

        uid = current_user_id()
        post = Post(
            title=data["title"],
            body=data["body"],
            author_id=uid,
            category_id=data.get("category_id"),
        )
        db.session.add(post)
        db.session.commit()
        return _serialize_post(post), 201


@ns.route("/<int:post_id>")
@ns.param("post_id", "Post id")
class PostDetail(Resource):
    @ns.doc(responses={200: "OK", 404: "Not found"})
    def get(self, post_id):
        post = db.session.get(Post, post_id)
        if not post:
            return json_error("Post not found", {}, 404)
        return _serialize_post(post), 200

    @ns.doc(security="Bearer")
    @jwt_required()
    @ns.expect(post_body, validate=False)
    @ns.doc(
        responses={
            200: "Updated",
            401: "Unauthorized",
            403: "Not the author",
            404: "Not found",
            422: "Validation error",
        }
    )
    def put(self, post_id):
        post = db.session.get(Post, post_id)
        if not post:
            return json_error("Post not found", {}, 404)
        if post.author_id != current_user_id():
            return json_error("You can only edit your own posts", {}, 403)

        try:
            data = PostCreateUpdateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return json_error("Validation error", err.messages, 422)

        if data.get("category_id") is not None:
            if not db.session.get(Category, data["category_id"]):
                return json_error(
                    "Invalid category",
                    {"category_id": ["category does not exist"]},
                    400,
                )

        post.title = data["title"]
        post.body = data["body"]
        post.category_id = data.get("category_id")
        db.session.commit()
        return _serialize_post(post), 200

    @ns.doc(security="Bearer")
    @jwt_required()
    @ns.doc(
        responses={
            204: "Deleted",
            401: "Unauthorized",
            403: "Not the author",
            404: "Not found",
        }
    )
    def delete(self, post_id):
        post = db.session.get(Post, post_id)
        if not post:
            return json_error("Post not found", {}, 404)
        if post.author_id != current_user_id():
            return json_error("You can only delete your own posts", {}, 403)
        db.session.delete(post)
        db.session.commit()
        return "", 204


@ns.route("/<int:post_id>/comments")
@ns.param("post_id", "Post id")
class PostComments(Resource):
    @ns.doc(responses={200: "Chronological comments", 404: "Post not found"})
    def get(self, post_id):
        post = db.session.get(Post, post_id)
        if not post:
            return json_error("Post not found", {}, 404)
        comments = (
            post.comments.order_by(Comment.created_at.asc()).all()
        )
        return [_serialize_comment(c) for c in comments], 200

    @ns.doc(security="Bearer")
    @jwt_required()
    @ns.expect(comment_body, validate=False)
    @ns.doc(
        responses={
            201: "Created",
            401: "Unauthorized",
            404: "Post not found",
            422: "Validation error",
        }
    )
    def post(self, post_id):
        post = db.session.get(Post, post_id)
        if not post:
            return json_error("Post not found", {}, 404)

        try:
            data = CommentCreateSchema().load(request.get_json(silent=True) or {})
        except ValidationError as err:
            return json_error("Validation error", err.messages, 422)

        comment = Comment(
            post_id=post_id,
            user_id=current_user_id(),
            content=data["content"],
        )
        db.session.add(comment)
        db.session.commit()
        return _serialize_comment(comment), 201


@ns.route("/<int:post_id>/comments/<int:comment_id>")
@ns.param("post_id", "Post id")
@ns.param("comment_id", "Comment id")
class PostCommentDetail(Resource):
    @ns.doc(security="Bearer")
    @jwt_required()
    @ns.doc(
        responses={
            204: "Deleted",
            401: "Unauthorized",
            403: "Forbidden",
            404: "Not found",
        }
    )
    def delete(self, post_id, comment_id):
        post = db.session.get(Post, post_id)
        if not post:
            return json_error("Post not found", {}, 404)
        comment = Comment.query.filter_by(id=comment_id, post_id=post_id).first()
        if not comment:
            return json_error("Comment not found", {}, 404)

        uid = current_user_id()
        if comment.user_id != uid and post.author_id != uid:
            return json_error(
                "Only the comment author or post author may delete this comment",
                {},
                403,
            )

        db.session.delete(comment)
        db.session.commit()
        return "", 204
