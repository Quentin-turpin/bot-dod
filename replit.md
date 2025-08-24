# Discord Admin Bot

## Overview

This is a Discord administration bot designed for managing support tickets and user accounts. The bot provides a comprehensive system for handling support tickets with automated thread creation, user management capabilities, and interactive panels for administrators. It integrates with PostgreSQL/Supabase for data persistence and uses Discord webhooks for notifications.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Bot Framework
- **Discord.py**: Uses the modern discord.py library with slash commands and Discord interactions
- **Command Structure**: Organized using Cogs for modular command management (tickets, users, admin)
- **Event Handling**: Separate event handlers for message processing and bot ready states
- **Interactive UI**: Utilizes Discord's View system with buttons and embeds for rich user interfaces

### Database Architecture
- **Database**: PostgreSQL via Supabase with asyncpg for async database operations
- **Connection Management**: Connection pooling for efficient database resource management
- **Schema Design**: 
  - Users table with roles (admin, support, user), grades, and suspension status
  - Support tickets table with status tracking, priority levels, and assignment capabilities
  - Account requests system for managing user onboarding

### Configuration Management
- **Environment Variables**: Centralized config system managing Discord tokens, database credentials, and webhook URLs
- **Channel Configuration**: Hardcoded channel IDs for ticket management (ID: 1392626696468959423)
- **Color Scheme**: Consistent Discord-themed color palette for embeds and UI elements

### Ticket Management System
- **Thread Integration**: Automatic thread creation in designated Discord forums for each ticket
- **Status Tracking**: Multi-state ticket workflow (open, in_progress, closed)
- **Priority System**: Four-tier priority classification (urgent, high, normal, low)
- **Assignment System**: Ability to assign tickets to support team members
- **Bidirectional Messaging**: Full two-way communication system:
  - Users send DMs to bot → Messages forwarded to forum threads (no database duplication)
  - Support staff reply in forum threads → Messages sent as DMs to ticket creators
  - Real-time message forwarding with visual confirmations (✅/❌ reactions)
- **Automatic Thread Creation**: Background monitoring system checks every 2 minutes for tickets without threads and creates them automatically

### User Management System
- **Role-Based Access**: Three-tier permission system (admin, support, user)
- **Account Lifecycle**: Complete CRUD operations for user accounts
- **Suspension System**: Ability to suspend/activate user accounts
- **Validation**: Email format validation and username uniqueness checks

### Administrative Panels
- **Interactive Dashboards**: Button-based navigation for different management functions
- **Real-time Updates**: Refresh capabilities for live data viewing
- **Statistics Display**: Comprehensive ticket and user statistics with visual representations

## External Dependencies

### Core Services
- **Discord API**: Primary integration for bot functionality, slash commands, and user interactions
- **Supabase/PostgreSQL**: Database hosting and management service
- **Discord Webhooks**: Two webhook endpoints for notifications (support and user channels)

### Python Libraries
- **discord.py**: Discord bot framework and API wrapper
- **asyncpg**: PostgreSQL async driver for database operations  
- **aiohttp**: HTTP client for webhook notifications and external API calls

### Infrastructure Requirements
- **Environment Variables**: DISCORD_TOKEN, SUPABASE_URL, SUPABASE_SERVICE_KEY, webhook URLs
- **Database Connection**: PostgreSQL connection string with pooling configuration
- **Discord Permissions**: Bot requires message content intent, member intent, and guild management permissions