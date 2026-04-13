"""Add composite indexes for list/search hot paths.

Revision ID: 20260412_idx
Revises:
Create Date: 2026-04-12

"""

from alembic import op

revision = "20260412_idx"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_posts_category_created "
            "ON posts (category_id, created_at)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_posts_author_created "
            "ON posts (author_id, created_at)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_comments_post_created "
            "ON comments (post_id, created_at)"
        )
    else:
        op.create_index(
            "ix_posts_category_created",
            "posts",
            ["category_id", "created_at"],
            unique=False,
        )
        op.create_index(
            "ix_posts_author_created",
            "posts",
            ["author_id", "created_at"],
            unique=False,
        )
        op.create_index(
            "ix_comments_post_created",
            "comments",
            ["post_id", "created_at"],
            unique=False,
        )


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute("DROP INDEX IF EXISTS ix_comments_post_created")
        op.execute("DROP INDEX IF EXISTS ix_posts_author_created")
        op.execute("DROP INDEX IF EXISTS ix_posts_category_created")
    else:
        op.drop_index("ix_comments_post_created", table_name="comments")
        op.drop_index("ix_posts_author_created", table_name="posts")
        op.drop_index("ix_posts_category_created", table_name="posts")
