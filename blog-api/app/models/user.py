from datetime import datetime, timezone

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    posts = db.relationship(
        "Post", back_populates="author", lazy="dynamic", foreign_keys="Post.author_id"
    )
    comments = db.relationship(
        "Comment", back_populates="user", lazy="dynamic", foreign_keys="Comment.user_id"
    )
