# MySQL Setup Guide

This project uses **MySQL 8.0+** (or MariaDB 10.5+) as the database backend.

## Quick Start

### Using Docker (Recommended)

```bash
# Start MySQL and Redis
docker-compose up -d

# Verify containers are running
docker-compose ps
```

The database will be available at:
- **Host**: `localhost`
- **Port**: `3306`
- **Database**: `nicecommerce`
- **Username**: `nicecommerce`
- **Password**: `nicecommerce`

### Local Installation

1. **Install MySQL:**
   - Windows: [MySQL Installer](https://dev.mysql.com/downloads/installer/)
   - macOS: `brew install mysql`
   - Linux: `sudo apt-get install mysql-server` (Ubuntu/Debian)

2. **Start MySQL:**
   ```bash
   # Windows: Start from Services
   # macOS: brew services start mysql
   # Linux: sudo systemctl start mysql
   ```

3. **Create Database:**
   ```bash
   mysql -u root -p
   
   CREATE DATABASE nicecommerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'nicecommerce'@'localhost' IDENTIFIED BY 'nicecommerce';
   GRANT ALL PRIVILEGES ON nicecommerce.* TO 'nicecommerce'@'localhost';
   FLUSH PRIVILEGES;
   EXIT;
   ```

4. **Configure Environment:**
   ```env
   DATABASE_URL=mysql://nicecommerce:nicecommerce@localhost:3306/nicecommerce
   ```

## Database Adapter

This project uses `mysqlclient` as the MySQL adapter. If you encounter installation issues, you can use `PyMySQL` as an alternative (pure Python, no compilation needed).

### Using mysqlclient (Default)

```bash
pip install mysqlclient
```

**Note**: On some systems, you may need to install MySQL development libraries:
- Ubuntu/Debian: `sudo apt-get install default-libmysqlclient-dev python3-dev`
- macOS: `brew install mysql pkg-config`
- Windows: Usually works with pre-compiled wheels

### Using PyMySQL (Alternative)

If `mysqlclient` installation fails, use PyMySQL:

1. Install PyMySQL:
   ```bash
   pip install PyMySQL
   ```

2. Add to your `settings/base.py` (before database configuration):
   ```python
   import pymysql
   pymysql.install_as_MySQLdb()
   ```

## Configuration

### Environment Variables

```env
# MySQL Database URL
DATABASE_URL=mysql://username:password@host:port/database

# Example:
DATABASE_URL=mysql://nicecommerce:nicecommerce@localhost:3306/nicecommerce
```

### Settings

The project is configured with MySQL-optimized settings:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            'isolation_level': 'read committed',
        },
    }
}
```

## Running Migrations

```bash
# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate
```

## Common Issues

### 1. Installation Error: `mysql_config not found`

**Solution:**
```bash
# Ubuntu/Debian
sudo apt-get install default-libmysqlclient-dev

# macOS
brew install mysql

# Then retry pip install mysqlclient
```

### 2. Connection Error: `Access denied`

**Solution:**
- Verify username and password
- Check user has proper permissions:
  ```sql
  GRANT ALL PRIVILEGES ON nicecommerce.* TO 'nicecommerce'@'localhost';
  FLUSH PRIVILEGES;
  ```

### 3. Character Encoding Issues

**Solution:**
- Ensure database uses `utf8mb4`:
  ```sql
  ALTER DATABASE nicecommerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
  ```

### 4. SQL Mode Errors

**Solution:**
- The settings already configure strict mode
- If issues persist, check MySQL version (8.0+ recommended)

## Backup and Restore

### Backup

```bash
# Using mysqldump
mysqldump -u nicecommerce -pnicecommerce nicecommerce > backup.sql

# Using Docker
docker-compose exec db mysqldump -u nicecommerce -pnicecommerce nicecommerce > backup.sql
```

### Restore

```bash
# Restore from backup
mysql -u nicecommerce -pnicecommerce nicecommerce < backup.sql

# Using Docker
docker-compose exec -T db mysql -u nicecommerce -pnicecommerce nicecommerce < backup.sql
```

## Performance Tuning

For production, consider these MySQL settings:

```ini
[mysqld]
innodb_buffer_pool_size = 1G
innodb_log_file_size = 256M
max_connections = 200
query_cache_size = 64M
```

## Migration from PostgreSQL

If you're migrating from PostgreSQL:

1. **Export data from PostgreSQL:**
   ```bash
   pg_dump -U user database > postgres_dump.sql
   ```

2. **Convert schema** (manual conversion needed for some types)

3. **Import to MySQL:**
   ```bash
   mysql -u user -p database < converted_dump.sql
   ```

**Note**: Some PostgreSQL-specific features may need manual conversion.

## Resources

- [MySQL Documentation](https://dev.mysql.com/doc/)
- [Django MySQL Backend](https://docs.djangoproject.com/en/stable/ref/databases/#mysql-notes)
- [mysqlclient Documentation](https://github.com/PyMySQL/mysqlclient)
- [PyMySQL Documentation](https://github.com/PyMySQL/PyMySQL)

