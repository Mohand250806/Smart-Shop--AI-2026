import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Check,
  ChevronLeft,
  ChevronRight,
  LogOut,
  MessageSquare,
  MessageSquarePlus,
  MoreVertical,
  Pencil,
  Plus,
  Search,
  Settings,
  Sparkles,
  Trash2,
  User,
  X,
} from 'lucide-react';
import { formatDate } from '../../utils/formatters';

export default function CopilotSidebar({
  conversations = [],
  activeId = null,
  onSelectConversation,
  onNewChat,
  onRenameConversation,
  onDeleteConversation,
  onOpenSettings,
  isCollapsed = false,
  onToggleCollapse,
  user = null,
  mobileOpen = false,
  onCloseMobile,
}) {
  const [searchQuery, setSearchQuery] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [editingTitle, setEditingTitle] = useState('');
  const [activeMenuId, setActiveMenuId] = useState(null);

  const filteredConversations = conversations.filter((c) =>
    (c.title || 'New Chat').toLowerCase().includes(searchQuery.toLowerCase().trim())
  );

  const startEditing = (conv, e) => {
    e.stopPropagation();
    setEditingId(conv.id);
    setEditingTitle(conv.title || 'New Chat');
    setActiveMenuId(null);
  };

  const submitRename = (convId, e) => {
    e?.stopPropagation();
    const clean = editingTitle.trim();
    if (clean) {
      onRenameConversation(convId, clean);
    }
    setEditingId(null);
  };

  const cancelRename = (e) => {
    e?.stopPropagation();
    setEditingId(null);
  };

  const handleDelete = (convId, e) => {
    e.stopPropagation();
    setActiveMenuId(null);
    onDeleteConversation(convId);
  };

  const content = (
    <div className="h-full flex flex-col bg-slate-50 dark:bg-[#121215] border-r border-slate-200 dark:border-zinc-800 transition-colors w-full select-none">
      {/* Top Header: Branding & Collapse Toggle */}
      <div className="p-3.5 flex items-center justify-between border-b border-slate-200 dark:border-zinc-800">
        {!isCollapsed && (
          <Link to="/" className="flex items-center gap-2 group">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-emerald-500 p-0.5 shadow-sm">
              <div className="h-full w-full bg-white dark:bg-zinc-900 rounded-[10px] flex items-center justify-center">
                <Sparkles className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              </div>
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-sm tracking-tight text-slate-900 dark:text-white font-display">
                  SMARTSHOP
                </span>
                <span className="text-[10px] font-bold px-1.5 py-0.2 rounded-md bg-indigo-100 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 font-mono">
                  Copilot
                </span>
              </div>
            </div>
          </Link>
        )}

        {isCollapsed && (
          <button
            type="button"
            onClick={onToggleCollapse}
            className="mx-auto flex h-8 w-8 items-center justify-center rounded-lg hover:bg-slate-200 dark:hover:bg-zinc-800 text-slate-500 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-white cursor-pointer"
            title="Expand sidebar"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        )}

        {!isCollapsed && (
          <button
            type="button"
            onClick={onToggleCollapse}
            className="hidden md:flex h-7 w-7 items-center justify-center rounded-lg hover:bg-slate-200 dark:hover:bg-zinc-800 text-slate-500 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-white transition-colors cursor-pointer"
            title="Collapse sidebar"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
        )}

        {/* Mobile close button */}
        <button
          type="button"
          onClick={onCloseMobile}
          className="md:hidden flex h-7 w-7 items-center justify-center rounded-lg hover:bg-slate-200 dark:hover:bg-zinc-800 text-slate-500 dark:text-zinc-400"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* New Chat Button */}
      <div className="p-3">
        <button
          type="button"
          onClick={() => {
            onNewChat();
            if (mobileOpen) onCloseMobile();
          }}
          className={`flex items-center gap-2 w-full rounded-xl border border-slate-300 dark:border-zinc-700 bg-white dark:bg-zinc-850 hover:bg-slate-100 dark:hover:bg-zinc-800 text-slate-800 dark:text-zinc-200 font-semibold text-xs sm:text-sm py-2 px-3 shadow-2xs hover:border-indigo-400 dark:hover:border-indigo-500/80 transition-all cursor-pointer ${
            isCollapsed ? 'justify-center p-2' : ''
          }`}
          title="New Chat"
        >
          <MessageSquarePlus className="h-4 w-4 text-indigo-600 dark:text-indigo-400 shrink-0" />
          {!isCollapsed && <span>New Chat</span>}
        </button>
      </div>

      {/* Search Input (only when expanded) */}
      {!isCollapsed && (
        <div className="px-3 pb-2">
          <div className="relative flex items-center">
            <Search className="absolute left-2.5 h-3.5 w-3.5 text-slate-400 dark:text-zinc-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search conversations..."
              className="w-full h-8 pl-8 pr-2.5 rounded-lg bg-slate-200/60 dark:bg-zinc-800/60 border border-transparent focus:border-indigo-400 focus:bg-white dark:focus:bg-zinc-900 text-xs text-slate-800 dark:text-zinc-200 placeholder:text-slate-400 dark:placeholder:text-zinc-500 outline-none transition-all"
            />
          </div>
        </div>
      )}

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto px-2 space-y-1 scrollbar-thin">
        {!isCollapsed && (
          <div className="px-2 pt-2 pb-1 text-[10px] font-mono uppercase font-bold tracking-wider text-slate-400 dark:text-zinc-500">
            Recent Chats
          </div>
        )}

        {filteredConversations.length === 0 ? (
          !isCollapsed && (
            <div className="px-3 py-6 text-center text-xs text-slate-400 dark:text-zinc-500">
              {searchQuery ? 'No matching chats found' : 'No conversations yet'}
            </div>
          )
        ) : (
          filteredConversations.map((conv) => {
            const isActive = activeId === conv.id;
            const isEditingThis = editingId === conv.id;

            if (isCollapsed) {
              return (
                <button
                  key={conv.id}
                  type="button"
                  onClick={() => onSelectConversation(conv.id)}
                  className={`w-full flex justify-center p-2.5 rounded-xl transition-colors cursor-pointer ${
                    isActive
                      ? 'bg-indigo-100 dark:bg-indigo-950/70 text-indigo-600 dark:text-indigo-400'
                      : 'text-slate-600 dark:text-zinc-400 hover:bg-slate-200/60 dark:hover:bg-zinc-800'
                  }`}
                  title={conv.title || 'Chat'}
                >
                  <MessageSquare className="h-4 w-4" />
                </button>
              );
            }

            return (
              <div
                key={conv.id}
                onClick={() => {
                  if (!isEditingThis) {
                    onSelectConversation(conv.id);
                    if (mobileOpen) onCloseMobile();
                  }
                }}
                className={`group relative flex items-center justify-between gap-1.5 px-3 py-2 rounded-xl text-xs transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-900 dark:text-indigo-200 font-semibold'
                    : 'text-slate-700 dark:text-zinc-300 hover:bg-slate-200/50 dark:hover:bg-zinc-800/60'
                }`}
              >
                {/* Title or Edit Input */}
                {isEditingThis ? (
                  <div
                    className="flex items-center gap-1 w-full"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <input
                      type="text"
                      value={editingTitle}
                      onChange={(e) => setEditingTitle(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') submitRename(conv.id, e);
                        if (e.key === 'Escape') cancelRename(e);
                      }}
                      autoFocus
                      className="flex-1 h-6 px-1.5 text-xs rounded bg-white dark:bg-zinc-900 border border-indigo-500 text-slate-900 dark:text-white outline-none"
                    />
                    <button
                      type="button"
                      onClick={(e) => submitRename(conv.id, e)}
                      className="p-1 rounded text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-950"
                      title="Save"
                    >
                      <Check className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      onClick={cancelRename}
                      className="p-1 rounded text-slate-400 hover:bg-slate-100 dark:hover:bg-zinc-800"
                      title="Cancel"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ) : (
                  <>
                    <div className="flex items-center gap-2 overflow-hidden flex-1">
                      <MessageSquare className={`h-3.5 w-3.5 shrink-0 ${isActive ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-400 dark:text-zinc-500'}`} />
                      <span className="truncate">{conv.title || 'Untitled Conversation'}</span>
                    </div>

                    {/* Action buttons (Rename / Delete) */}
                    <div className="flex items-center opacity-0 group-hover:opacity-100 transition-opacity">
                      <button
                        type="button"
                        onClick={(e) => startEditing(conv, e)}
                        className="p-1 rounded hover:bg-slate-200 dark:hover:bg-zinc-700 text-slate-400 hover:text-slate-700 dark:hover:text-zinc-200 transition-colors"
                        title="Rename conversation"
                      >
                        <Pencil className="h-3 w-3" />
                      </button>
                      <button
                        type="button"
                        onClick={(e) => handleDelete(conv.id, e)}
                        className="p-1 rounded hover:bg-rose-100 dark:hover:bg-rose-950 text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 transition-colors"
                        title="Delete conversation"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  </>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Bottom User Profile & Settings Section */}
      <div className="p-2 border-t border-slate-200 dark:border-zinc-800 space-y-1">
        {/* Settings button */}
        <button
          type="button"
          onClick={onOpenSettings}
          className={`flex items-center gap-2.5 w-full rounded-xl p-2 text-xs font-medium text-slate-700 dark:text-zinc-300 hover:bg-slate-200/60 dark:hover:bg-zinc-850 transition-colors cursor-pointer ${
            isCollapsed ? 'justify-center' : ''
          }`}
          title="Copilot Settings"
        >
          <Settings className="h-4 w-4 text-slate-500 dark:text-zinc-400 shrink-0" />
          {!isCollapsed && <span>Settings</span>}
        </button>

        {/* User profile item */}
        <div
          className={`flex items-center gap-2.5 p-2 rounded-xl text-xs text-slate-800 dark:text-zinc-200 ${
            isCollapsed ? 'justify-center' : ''
          }`}
        >
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-600 text-white font-bold text-xs uppercase shrink-0">
            {user?.name ? user.name.slice(0, 2).toUpperCase() : <User className="h-3.5 w-3.5" />}
          </div>
          {!isCollapsed && (
            <div className="flex-1 truncate">
              <div className="font-semibold truncate">{user?.name || 'Guest User'}</div>
              <div className="text-[10px] text-slate-400 dark:text-zinc-500 truncate">
                {user?.email || 'Local Session'}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside
        className={`hidden md:flex flex-col shrink-0 transition-all duration-200 ${
          isCollapsed ? 'w-16' : 'w-64 lg:w-72'
        }`}
      >
        {content}
      </aside>

      {/* Mobile Drawer with Overlay Backdrop */}
      {mobileOpen && (
        <div className="md:hidden fixed inset-0 z-50 flex">
          <div
            className="fixed inset-0 bg-black/50 backdrop-blur-xs transition-opacity"
            onClick={onCloseMobile}
          />
          <div className="relative w-72 max-w-[85vw] h-full shadow-2xl z-10 animate-in slide-in-from-left duration-200">
            {content}
          </div>
        </div>
      )}
    </>
  );
}
