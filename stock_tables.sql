-- ----------------------------
-- Table structure for guba_note
-- ----------------------------
DROP TABLE IF EXISTS `guba_note`;
CREATE TABLE `guba_note` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT '自增ID',
  `note_id` varchar(64) NOT NULL COMMENT '帖子ID',
  `title` text DEFAULT NULL COMMENT '帖子标题',
  `content` text DEFAULT NULL COMMENT '帖子内容',
  `publish_time` varchar(64) DEFAULT NULL COMMENT '发布时间',
  `read_count` varchar(64) DEFAULT NULL COMMENT '阅读数',
  `comment_count` varchar(64) DEFAULT NULL COMMENT '评论数',
  `author_id` varchar(64) DEFAULT NULL COMMENT '作者ID',
  `author_name` varchar(255) DEFAULT NULL COMMENT '作者昵称',
  `stock_code` varchar(64) DEFAULT NULL COMMENT '股票代码',
  `url` text DEFAULT NULL COMMENT '帖子链接',
  `create_time` bigint DEFAULT NULL COMMENT '爬取时间戳',
  `last_modify_time` bigint DEFAULT NULL COMMENT '最后修改时间戳',
  `source_keyword` text DEFAULT NULL COMMENT '搜索来源关键字',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_guba_note_note_id` (`note_id`),
  KEY `idx_guba_note_stock_code` (`stock_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='东方财富股吧帖子';

-- ----------------------------
-- Table structure for guba_comment
-- ----------------------------
DROP TABLE IF EXISTS `guba_comment`;
CREATE TABLE `guba_comment` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT '自增ID',
  `comment_id` varchar(64) NOT NULL COMMENT '评论ID',
  `note_id` varchar(64) NOT NULL COMMENT '帖子ID',
  `content` text DEFAULT NULL COMMENT '评论内容',
  `publish_time` varchar(64) DEFAULT NULL COMMENT '发布时间',
  `author_id` varchar(64) DEFAULT NULL COMMENT '作者ID',
  `author_name` varchar(255) DEFAULT NULL COMMENT '作者昵称',
  `like_count` varchar(64) DEFAULT NULL COMMENT '点赞数',
  `create_time` bigint DEFAULT NULL COMMENT '爬取时间戳',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_guba_comment_comment_id` (`comment_id`),
  KEY `idx_guba_comment_note_id` (`note_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='东方财富股吧评论';

-- ----------------------------
-- Table structure for xueqiu_note
-- ----------------------------
DROP TABLE IF EXISTS `xueqiu_note`;
CREATE TABLE `xueqiu_note` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT '自增ID',
  `note_id` varchar(64) NOT NULL COMMENT '帖子ID',
  `title` text DEFAULT NULL COMMENT '帖子标题',
  `content` text DEFAULT NULL COMMENT '帖子内容',
  `publish_time` varchar(64) DEFAULT NULL COMMENT '发布时间',
  `author_id` varchar(64) DEFAULT NULL COMMENT '作者ID',
  `author_name` varchar(255) DEFAULT NULL COMMENT '作者昵称',
  `like_count` varchar(64) DEFAULT NULL COMMENT '点赞数',
  `reply_count` varchar(64) DEFAULT NULL COMMENT '评论数',
  `share_count` varchar(64) DEFAULT NULL COMMENT '分享数',
  `symbol` varchar(64) DEFAULT NULL COMMENT '股票代码/Symbol',
  `url` text DEFAULT NULL COMMENT '帖子链接',
  `create_time` bigint DEFAULT NULL COMMENT '爬取时间戳',
  `last_modify_time` bigint DEFAULT NULL COMMENT '最后修改时间戳',
  `source_keyword` text DEFAULT NULL COMMENT '搜索来源关键字',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_xueqiu_note_note_id` (`note_id`),
  KEY `idx_xueqiu_note_symbol` (`symbol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='雪球帖子';

-- ----------------------------
-- Table structure for xueqiu_comment
-- ----------------------------
DROP TABLE IF EXISTS `xueqiu_comment`;
CREATE TABLE `xueqiu_comment` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT '自增ID',
  `comment_id` varchar(64) NOT NULL COMMENT '评论ID',
  `note_id` varchar(64) NOT NULL COMMENT '帖子ID',
  `content` text DEFAULT NULL COMMENT '评论内容',
  `publish_time` varchar(64) DEFAULT NULL COMMENT '发布时间',
  `author_id` varchar(64) DEFAULT NULL COMMENT '作者ID',
  `author_name` varchar(255) DEFAULT NULL COMMENT '作者昵称',
  `like_count` varchar(64) DEFAULT NULL COMMENT '点赞数',
  `create_time` bigint DEFAULT NULL COMMENT '爬取时间戳',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_xueqiu_comment_comment_id` (`comment_id`),
  KEY `idx_xueqiu_comment_note_id` (`note_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='雪球评论';
