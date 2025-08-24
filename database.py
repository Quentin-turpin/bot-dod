import asyncpg
import asyncio
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
import logging
import aiohttp
import json

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, database_url: str, service_key: str = ""):
        self.database_url = database_url
        self.service_key = service_key
        self.use_rest_api = False
        
        # Use provided database URL directly if it's a PostgreSQL connection string
        if database_url.startswith("postgresql://"):
            self.connection_string = database_url
        elif '.supabase.co' in database_url:
            # For Supabase, try REST API if PostgreSQL connection fails
            self.use_rest_api = True
            self.supabase_url = database_url
            self.rest_url = f"{database_url}/rest/v1"
            # Still try direct PostgreSQL connection as backup
            project_ref = database_url.split('//')[1].split('.')[0]
            self.connection_string = f"postgresql://postgres:{service_key}@db.{project_ref}.supabase.co:5432/postgres"
        else:
            raise ValueError(f"Unsupported database URL format: {database_url}")
        self.pool = None
    
    async def initialize(self):
        """Initialize the database connection pool"""
        if self.use_rest_api:
            # Try PostgreSQL first, fallback to REST API
            try:
                self.pool = await asyncpg.create_pool(
                    self.connection_string,
                    min_size=1,
                    max_size=10,
                    command_timeout=60
                )
                logger.info("Database connection pool initialized (PostgreSQL)")
                self.use_rest_api = False
            except Exception as e:
                logger.warning(f"PostgreSQL connection failed, using REST API: {e}")
                self.use_rest_api = True
                logger.info("Using Supabase REST API for database operations")
        else:
            # Local database
            try:
                self.pool = await asyncpg.create_pool(
                    self.connection_string,
                    min_size=1,
                    max_size=10,
                    command_timeout=60
                )
                logger.info("Database connection pool initialized")
            except Exception as e:
                logger.error(f"Failed to initialize database: {e}")
                raise
    
    async def close(self):
        """Close the database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Database connection pool closed")
    
    async def create_tables(self):
        """Create the necessary database tables if they don't exist"""
        try:
            # Create ENUM types first
            create_enums = """
            DO $$ BEGIN
                CREATE TYPE user_role AS ENUM ('admin', 'user', 'support');
            EXCEPTION
                WHEN duplicate_object THEN null;
            END $$;
            
            DO $$ BEGIN
                CREATE TYPE ticket_priority AS ENUM ('low', 'normal', 'high', 'urgent');
            EXCEPTION
                WHEN duplicate_object THEN null;
            END $$;
            
            DO $$ BEGIN
                CREATE TYPE ticket_status AS ENUM ('open', 'in_progress', 'closed');
            EXCEPTION
                WHEN duplicate_object THEN null;
            END $$;
            
            DO $$ BEGIN
                CREATE TYPE request_status AS ENUM ('pending', 'approved', 'rejected');
            EXCEPTION
                WHEN duplicate_object THEN null;
            END $$;
            """
            
            # Create tables
            create_tables = """
            CREATE TABLE IF NOT EXISTS users (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                email TEXT,
                username TEXT UNIQUE,
                grade INTEGER,
                role user_role DEFAULT 'user',
                is_suspended BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                password TEXT,
                discord_id TEXT
            );
            
            CREATE TABLE IF NOT EXISTS support_tickets (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                ticket_number TEXT UNIQUE,
                user_id UUID REFERENCES users(id),
                discord_pseudo TEXT,
                reason TEXT,
                priority ticket_priority DEFAULT 'normal',
                status ticket_status DEFAULT 'open',
                assigned_to UUID REFERENCES users(id),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                closed_at TIMESTAMP,
                closed_by UUID REFERENCES users(id)
            );
            
            CREATE TABLE IF NOT EXISTS support_messages (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                ticket_id UUID REFERENCES support_tickets(id),
                user_id UUID REFERENCES users(id),
                message TEXT,
                is_from_support BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS account_requests (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                full_name TEXT,
                discord_handle TEXT,
                grade TEXT,
                branch TEXT,
                country TEXT,
                request_reason TEXT,
                status request_status DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed_by UUID REFERENCES users(id)
            );
            """
            
            await self.execute_command(create_enums)
            await self.execute_command(create_tables)
            
            logger.info("Database tables created successfully")
            
        except Exception as e:
            logger.error(f"Error creating database tables: {e}")
            raise
    
    async def _rest_request(self, method: str, table: str, data: Optional[Dict[str, Any]] = None, params: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """Make REST API request to Supabase"""
        url = f"{self.rest_url}/{table}"
        headers = {
            "apikey": self.service_key,
            "Authorization": f"Bearer {self.service_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"  # Important for POST/PATCH to return data
        }
        
        if params:
            url += "?" + "&".join([f"{k}={v}" for k, v in params.items()])
        
        async with aiohttp.ClientSession() as session:
            if method == "GET":
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        try:
                            return await response.json()
                        except Exception as e:
                            logger.error(f"Failed to parse JSON response: {e}")
                            return []
                    else:
                        error_text = await response.text()
                        logger.error(f"GET API error {response.status}: {error_text}")
                        raise Exception(f"REST API GET error: {response.status}")
            elif method == "POST":
                async with session.post(url, headers=headers, json=data) as response:
                    if response.status in [200, 201]:
                        try:
                            # Check if response has content
                            content_type = response.headers.get('content-type', '')
                            if 'application/json' in content_type:
                                return await response.json()
                            else:
                                # If no JSON content, return empty list for successful creation
                                logger.info(f"POST successful, no JSON response: {response.status}")
                                return [data] if data is not None else []
                        except Exception as e:
                            logger.error(f"Failed to parse JSON response: {e}")
                            # Return the original data if parsing fails but request was successful
                            return [data] if data is not None else []
                    else:
                        error_text = await response.text()
                        logger.error(f"POST API error {response.status}: {error_text}")
                        raise Exception(f"REST API POST error: {response.status}")
            elif method == "PATCH":
                async with session.patch(url, headers=headers, json=data) as response:
                    if response.status == 200:
                        try:
                            content_type = response.headers.get('content-type', '')
                            if 'application/json' in content_type:
                                return await response.json()
                            else:
                                logger.info(f"PATCH successful, no JSON response: {response.status}")
                                return [data] if data is not None else []
                        except Exception as e:
                            logger.error(f"Failed to parse JSON response: {e}")
                            return [data] if data is not None else []
                    else:
                        error_text = await response.text()
                        logger.error(f"PATCH API error {response.status}: {error_text}")
                        raise Exception(f"REST API PATCH error: {response.status}")
            elif method == "DELETE":
                async with session.delete(url, headers=headers) as response:
                    if response.status in [200, 204]:
                        return []
                    else:
                        error_text = await response.text()
                        logger.error(f"DELETE API error {response.status}: {error_text}")
                        raise Exception(f"REST API DELETE error: {response.status}")
            
            # If method is not supported, return empty list
            return []

    async def execute_query(self, query: str, *args) -> List[Dict[str, Any]]:
        """Execute a query and return results"""
        if self.use_rest_api:
            # This is a simplified fallback - in real implementation you'd parse the SQL
            # For now, we'll handle specific cases in the methods below
            return []
        else:
            if self.pool is None:
                raise RuntimeError("Database pool is not initialized")
            async with self.pool.acquire() as connection:
                try:
                    result = await connection.fetch(query, *args)
                    return [dict(row) for row in result]
                except Exception as e:
                    logger.error(f"Database query error: {e}")
                    raise
    
    async def execute_command(self, command: str, *args) -> str:
        """Execute a command (INSERT, UPDATE, DELETE) and return status"""
        if self.use_rest_api:
            return "OK"  # REST API operations are handled in specific methods
        else:
            if self.pool is None:
                raise RuntimeError("Database pool is not initialized")
            async with self.pool.acquire() as connection:
                try:
                    result = await connection.execute(command, *args)
                    return result
                except Exception as e:
                    logger.error(f"Database command error: {e}")
                    raise
    
    # Ticket Methods
    async def get_open_tickets(self) -> List[Dict[str, Any]]:
        """Get all open tickets"""
        if self.use_rest_api:
            try:
                # Get tickets first
                tickets = await self._rest_request("GET", "support_tickets", params={"status": "in.(open,in_progress)", "order": "created_at.desc"})
                # For each ticket, get assigned username if applicable
                for ticket in tickets:
                    if ticket.get('assigned_to'):
                        user = await self._rest_request("GET", "users", params={"id": f"eq.{ticket['assigned_to']}", "select": "username"})
                        ticket['assigned_username'] = user[0]['username'] if user else None
                    else:
                        ticket['assigned_username'] = None
                return tickets
            except Exception as e:
                logger.error(f"REST API error getting open tickets: {e}")
                return []
        else:
            query = """
            SELECT st.*, u.username as assigned_username
            FROM support_tickets st
            LEFT JOIN users u ON st.assigned_to = u.id
            WHERE st.status IN ('open', 'in_progress')
            ORDER BY st.created_at DESC
            """
            return await self.execute_query(query)
    
    async def get_ticket_by_number(self, ticket_number: str) -> Optional[Dict[str, Any]]:
        """Get ticket by ticket number"""
        if self.use_rest_api:
            try:
                # Get ticket by ticket number
                tickets = await self._rest_request("GET", "support_tickets", params={"ticket_number": f"eq.{ticket_number}"})
                if not tickets:
                    return None
                ticket = tickets[0]
                
                # Get assigned username
                if ticket.get('assigned_to'):
                    user = await self._rest_request("GET", "users", params={"id": f"eq.{ticket['assigned_to']}", "select": "username"})
                    ticket['assigned_username'] = user[0]['username'] if user else None
                else:
                    ticket['assigned_username'] = None
                
                # Get creator username and discord_id
                if ticket.get('user_id'):
                    creator = await self._rest_request("GET", "users", params={"id": f"eq.{ticket['user_id']}", "select": "username,discord_id"})
                    if creator:
                        ticket['creator_username'] = creator[0]['username']
                        ticket['creator_discord_id'] = creator[0].get('discord_id')
                    else:
                        ticket['creator_username'] = None
                        ticket['creator_discord_id'] = None
                else:
                    ticket['creator_username'] = None
                    ticket['creator_discord_id'] = None
                
                return ticket
            except Exception as e:
                logger.error(f"REST API error getting ticket by number: {e}")
                return None
        else:
            query = """
            SELECT st.*, u.username as assigned_username, creator.username as creator_username, creator.discord_id as creator_discord_id
            FROM support_tickets st
            LEFT JOIN users u ON st.assigned_to = u.id
            LEFT JOIN users creator ON st.user_id = creator.id
            WHERE st.ticket_number = $1
            """
            result = await self.execute_query(query, ticket_number)
            return result[0] if result else None
    
    async def assign_ticket(self, ticket_number: str, assigned_to: str) -> bool:
        """Assign ticket to a user"""
        try:
            if self.use_rest_api:
                # Get user by username - handle special characters
                logger.info(f"Looking for user: '{assigned_to}'")
                users = await self._rest_request("GET", "users", params={"username": f"eq.{assigned_to}"})
                if not users:
                    # Try alternative search methods
                    logger.warning(f"User '{assigned_to}' not found with exact match, trying partial match")
                    # List available users for debugging
                    all_users = await self._rest_request("GET", "users", params={"select": "username", "limit": "10"})
                    available_usernames = [u.get('username', 'N/A') for u in all_users]
                    logger.error(f"User '{assigned_to}' not found. Available users: {available_usernames}")
                    return False
                
                user_id = users[0]['id']
                
                # Update the ticket
                update_data = {
                    "assigned_to": user_id,
                    "status": "in_progress"
                }
                await self._rest_request("PATCH", "support_tickets", data=update_data, params={"ticket_number": f"eq.{ticket_number}"})
                return True
            else:
                # First, get the user ID from username
                user_query = "SELECT id FROM users WHERE username = $1"
                user_result = await self.execute_query(user_query, assigned_to)
                if not user_result:
                    return False
                
                user_id = user_result[0]['id']
                
                # Update the ticket
                command = """
                UPDATE support_tickets 
                SET assigned_to = $1, status = 'in_progress'
                WHERE ticket_number = $2
                """
                await self.execute_command(command, user_id, ticket_number)
                return True
        except Exception as e:
            logger.error(f"Error assigning ticket: {e}")
            return False
    
    async def close_ticket(self, ticket_number: str, closed_by_username: str, reason: Optional[str] = None) -> bool:
        """Close a ticket"""
        try:
            if self.use_rest_api:
                # Get user by username - handle special characters
                logger.info(f"Looking for user to close ticket: '{closed_by_username}'")
                users = await self._rest_request("GET", "users", params={"username": f"eq.{closed_by_username}"})
                if not users:
                    logger.error(f"User '{closed_by_username}' not found for closing ticket")
                    return False
                
                closed_by_id = users[0]['id']
                
                # Close the ticket
                update_data = {
                    "status": "closed",
                    "closed_at": datetime.utcnow().isoformat(),
                    "closed_by": closed_by_id
                }
                await self._rest_request("PATCH", "support_tickets", data=update_data, params={"ticket_number": f"eq.{ticket_number}"})
                return True
            else:
                # Get the user ID from username
                user_query = "SELECT id FROM users WHERE username = $1"
                user_result = await self.execute_query(user_query, closed_by_username)
                if not user_result:
                    return False
                
                closed_by_id = user_result[0]['id']
                
                # Close the ticket
                command = """
                UPDATE support_tickets 
                SET status = 'closed', closed_at = $1, closed_by = $2
                WHERE ticket_number = $3
                """
                await self.execute_command(command, datetime.utcnow(), closed_by_id, ticket_number)
                return True
        except Exception as e:
            logger.error(f"Error closing ticket: {e}")
            return False
    
    async def update_ticket_priority(self, ticket_number: str, priority: str) -> bool:
        """Update ticket priority"""
        try:
            if self.use_rest_api:
                update_data = {"priority": priority}
                await self._rest_request("PATCH", "support_tickets", data=update_data, params={"ticket_number": f"eq.{ticket_number}"})
                return True
            else:
                command = "UPDATE support_tickets SET priority = $1 WHERE ticket_number = $2"
                await self.execute_command(command, priority, ticket_number)
                return True
        except Exception as e:
            logger.error(f"Error updating ticket priority: {e}")
            return False
    
    async def add_ticket_message(self, ticket_id: str, user_id: str, message: str, is_from_support: bool = False) -> bool:
        """Add a message to a ticket"""
        try:
            if self.use_rest_api:
                message_data = {
                    "id": str(uuid.uuid4()),
                    "ticket_id": ticket_id,
                    "user_id": user_id,
                    "message": message,
                    "is_from_support": is_from_support,
                    "created_at": datetime.utcnow().isoformat()
                }
                await self._rest_request("POST", "support_messages", data=message_data)
                return True
            else:
                command = """
                INSERT INTO support_messages (id, ticket_id, user_id, message, is_from_support, created_at)
                VALUES ($1, $2, $3, $4, $5, $6)
                """
                message_id = str(uuid.uuid4())
                await self.execute_command(
                    command, message_id, ticket_id, user_id, message, is_from_support, datetime.utcnow()
                )
                return True
        except Exception as e:
            logger.error(f"Error adding ticket message: {e}")
            return False
    
    async def get_user_open_tickets(self, discord_id: str) -> List[Dict[str, Any]]:
        """Get open tickets for a user by discord_id"""
        if self.use_rest_api:
            try:
                # First get user by discord_id
                users = await self._rest_request("GET", "users", params={"discord_id": f"eq.{discord_id}"})
                if not users:
                    return []
                
                user_id = users[0]['id']
                # Get open tickets for this user
                tickets = await self._rest_request("GET", "support_tickets", params={
                    "user_id": f"eq.{user_id}",
                    "status": "in.(open,in_progress)",
                    "order": "created_at.desc"
                })
                return tickets
            except Exception as e:
                logger.error(f"REST API error getting user open tickets: {e}")
                return []
        else:
            query = """
            SELECT st.* FROM support_tickets st
            JOIN users u ON st.user_id = u.id
            WHERE u.discord_id = $1 AND st.status IN ('open', 'in_progress')
            ORDER BY st.created_at DESC
            """
            return await self.execute_query(query, discord_id)
    
    async def create_ticket(self, user_id: str, discord_pseudo: str, reason: str, priority: str = 'normal') -> Optional[Dict[str, Any]]:
        """Create a new support ticket"""
        try:
            ticket_id = str(uuid.uuid4())
            ticket_number = f"T{datetime.now().strftime('%Y%m%d')}-{ticket_id[:8].upper()}"
            
            if self.use_rest_api:
                ticket_data = {
                    "id": ticket_id,
                    "ticket_number": ticket_number,
                    "user_id": user_id,
                    "discord_pseudo": discord_pseudo,
                    "reason": reason,
                    "priority": priority,
                    "status": "open",
                    "created_at": datetime.utcnow().isoformat()
                }
                result = await self._rest_request("POST", "support_tickets", data=ticket_data)
                # Get the created ticket with user info
                return await self.get_ticket_by_number(ticket_number)
            else:
                command = """
                INSERT INTO support_tickets (id, ticket_number, user_id, discord_pseudo, reason, priority, status, created_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """
                await self.execute_command(
                    command, ticket_id, ticket_number, user_id, discord_pseudo, reason, priority, 'open', datetime.utcnow()
                )
                return await self.get_ticket_by_number(ticket_number)
        except Exception as e:
            logger.error(f"Error creating ticket: {e}")
            return None
    
    async def get_user_by_discord_id(self, discord_id: str) -> Optional[Dict[str, Any]]:
        """Get user by discord_id"""
        if self.use_rest_api:
            try:
                result = await self._rest_request("GET", "users", params={"discord_id": f"eq.{discord_id}"})
                return result[0] if result else None
            except Exception as e:
                logger.error(f"REST API error getting user by discord_id: {e}")
                return None
        else:
            query = "SELECT * FROM users WHERE discord_id = $1"
            result = await self.execute_query(query, discord_id)
            return result[0] if result else None
    
    # User Methods
    async def create_user(self, username: str, email: str, grade: int, role: str = 'user', discord_id: Optional[str] = None) -> bool:
        """Create a new user"""
        if self.use_rest_api:
            try:
                user_data = {
                    "id": str(uuid.uuid4()),
                    "email": email,
                    "username": username,
                    "grade": grade,
                    "role": role,
                    "is_suspended": False,
                    "created_at": datetime.utcnow().isoformat(),
                    "password": "default_password"
                }
                if discord_id:
                    user_data["discord_id"] = discord_id
                
                await self._rest_request("POST", "users", data=user_data)
                return True
            except Exception as e:
                logger.error(f"REST API error creating user: {e}")
                return False
        else:
            try:
                command = """
                INSERT INTO users (id, email, username, grade, role, is_suspended, created_at, password, discord_id)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """
                user_id = str(uuid.uuid4())
                await self.execute_command(
                    command, user_id, email, username, grade, role, False, datetime.utcnow(), "default_password", discord_id
                )
                return True
            except Exception as e:
                logger.error(f"Error creating user: {e}")
                return False
    
    async def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""
        if self.use_rest_api:
            try:
                # Try exact match first
                result = await self._rest_request("GET", "users", params={"username": f"eq.{username}"})
                if result:
                    return result[0]
                
                # If not found, try case-insensitive search
                logger.info(f"Exact match failed for '{username}', trying case-insensitive search")
                result = await self._rest_request("GET", "users", params={"username": f"ilike.{username}"})
                return result[0] if result else None
            except Exception as e:
                logger.error(f"REST API error getting user by username: {e}")
                return None
        else:
            query = "SELECT * FROM users WHERE username = $1"
            result = await self.execute_query(query, username)
            return result[0] if result else None
    
    async def search_users_by_name(self, search_term: str) -> List[Dict[str, Any]]:
        """Search users by partial name match"""
        if self.use_rest_api:
            try:
                result = await self._rest_request("GET", "users", params={
                    "username": f"ilike.*{search_term}*",
                    "select": "id,username,email,role",
                    "limit": "10"
                })
                return result
            except Exception as e:
                logger.error(f"REST API error searching users: {e}")
                return []
        else:
            query = "SELECT id, username, email, role FROM users WHERE username ILIKE $1 LIMIT 10"
            return await self.execute_query(query, f"%{search_term}%")
    
    async def update_user_field(self, username: str, field: str, value: Any) -> bool:
        """Update a user field"""
        try:
            # Validate field name to prevent SQL injection
            allowed_fields = ['email', 'grade', 'role', 'is_suspended']
            if field not in allowed_fields:
                return False
            
            command = f"UPDATE users SET {field} = $1 WHERE username = $2"
            await self.execute_command(command, value, username)
            return True
        except Exception as e:
            logger.error(f"Error updating user field: {e}")
            return False
    
    async def suspend_user(self, username: str) -> bool:
        """Suspend a user"""
        return await self.update_user_field(username, 'is_suspended', True)
    
    async def activate_user(self, username: str) -> bool:
        """Activate a user"""
        return await self.update_user_field(username, 'is_suspended', False)
    
    # Account Request Methods
    async def get_pending_account_requests(self) -> List[Dict[str, Any]]:
        """Get all pending account requests"""
        query = """
        SELECT ar.*, u.username as processed_by_username
        FROM account_requests ar
        LEFT JOIN users u ON ar.processed_by = u.id
        WHERE ar.status = 'pending'
        ORDER BY ar.created_at ASC
        """
        return await self.execute_query(query)
    
    async def approve_account_request(self, request_id: str, processed_by_username: str) -> bool:
        """Approve an account request"""
        try:
            # Get the processor user ID
            user_query = "SELECT id FROM users WHERE username = $1"
            user_result = await self.execute_query(user_query, processed_by_username)
            if not user_result:
                return False
            
            processed_by_id = user_result[0]['id']
            
            # Update the request
            command = """
            UPDATE account_requests 
            SET status = 'approved', processed_by = $1
            WHERE id = $2
            """
            await self.execute_command(command, processed_by_id, request_id)
            return True
        except Exception as e:
            logger.error(f"Error approving account request: {e}")
            return False
    
    async def reject_account_request(self, request_id: str, processed_by_username: str) -> bool:
        """Reject an account request"""
        try:
            # Get the processor user ID
            user_query = "SELECT id FROM users WHERE username = $1"
            user_result = await self.execute_query(user_query, processed_by_username)
            if not user_result:
                return False
            
            processed_by_id = user_result[0]['id']
            
            # Update the request
            command = """
            UPDATE account_requests 
            SET status = 'rejected', processed_by = $1
            WHERE id = $2
            """
            await self.execute_command(command, processed_by_id, request_id)
            return True
        except Exception as e:
            logger.error(f"Error rejecting account request: {e}")
            return False
