import { useState, useRef, useEffect } from 'react';
import { SendOutlined, CloseOutlined, MessageOutlined, RobotOutlined, UserOutlined } from '@ant-design/icons';
import { Alert, Button, Input, List, Typography } from 'antd';
import { sendChatMessage } from '../api/client';
import { useNavigate } from 'react-router-dom';
import { useCurrentUser, vnd } from '../UserContext';
import { buildChatHistory, validateAssistantResult, validateTransferDraft } from '../utils/assistant';
import AssistantResult from './AssistantResult';
import './ChatBox.css';

const { Text } = Typography;

function formatWalletAnswer(answer, walletId) {
  const isBalance = answer.balance !== undefined;
  const amounts = isBalance
    ? [answer.balance] : [answer.incoming, answer.outgoing, answer.net];
  if (
    answer.source !== 'local_database' ||
    answer.wallet_id !== walletId ||
    answer.currency !== 'VND' ||
    amounts.some((amount) => typeof amount !== 'string' || !/^-?\d+(\.\d{1,2})?$/.test(amount)) ||
    (!isBalance && (!Number.isInteger(answer.transfer_count) || answer.transfer_count < 0))
  ) {
    throw new Error('The local wallet response did not match the selection.');
  }
  return {
    content: isBalance
      ? `Current balance: ${vnd(answer.balance)}`
      : [
        'All completed transfers (all dates):',
        `Transfers: ${answer.transfer_count}`,
        `Incoming: ${vnd(answer.incoming)}`,
        `Outgoing: ${vnd(answer.outgoing)}`,
        `Net transfers: ${vnd(answer.net)}`,
        'Transfers are not necessarily income or spending.'
      ].join('\n'),
    historyContent: isBalance
      ? 'The selected wallet balance was displayed privately; its value is not available to the model.'
      : 'The selected wallet all-time completed-transfer summary was displayed privately; its values are not available to the model.'
  };
}

function ChatBox() {
  const { user, wallet, selectionVersion } = useCurrentUser();
  const [open, setOpen] = useState(false);
  return (
    <ChatSession
      key={`${user?.id}:${wallet?.id}:${selectionVersion}`}
      open={open}
      setOpen={setOpen}
    />
  );
}

function ChatSession({ open, setOpen }) {
  const { user, wallet, wallets, walletChat, selectUser } = useCurrentUser();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const sendingRef = useRef(false);
  const openButtonRef = useRef(null);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, open]);

  const clearChat = () => {
    if (sendingRef.current) return;
    setMessages([]);
    setInput('');
    setError('');
  };

  const handleSend = async () => {
    const text = input.trim();
    if (!text || sendingRef.current || !walletChat.token || !wallet) return;

    sendingRef.current = true;
    setError('');
    setInput('');
    setLoading(true);
    const previousMessages = messages;
    const history = buildChatHistory(previousMessages);
    setMessages([...previousMessages, { role: 'user', content: text }]);

    try {
      const { reply, wallet_results: results, assistant_results: assistantResults = [] } = await sendChatMessage(text, history, walletChat.token);
      if (
        typeof reply !== 'string' || reply.length > 4000 ||
        !Array.isArray(results) || results.length > 2 ||
        !Array.isArray(assistantResults) || results.length + assistantResults.length > 2 ||
        (!reply.trim() && results.length === 0 && assistantResults.length === 0)
      ) {
        throw new Error('The chat service returned an invalid reply.');
      }
      const facts = results.map((answer) => formatWalletAnswer(answer, wallet.id));
      const privateResults = assistantResults.map((answer) => validateAssistantResult(answer, wallet.id));
      setMessages([
        ...previousMessages,
        { role: 'user', content: text },
        {
          role: 'assistant',
          content: facts.length ? facts.map((fact) => fact.content).join('\n\n') : privateResults.length ? '' : reply,
          historyContent: facts.length
            ? facts.map((fact) => fact.historyContent).join(' ') : reply,
          walletData: facts.length > 0 || privateResults.length > 0,
          assistantResults: privateResults
        },
      ]);
    } catch (err) {
      setMessages(previousMessages);
      setInput(text);
      const message = err.response?.data?.message;
      setError(
        typeof message === 'string'
          ? message
          : err.isAxiosError
            ? err.response
              ? 'The chat request failed. Please try again.'
              : 'Cannot reach the chat service. Please try again.'
            : 'The chat service returned an invalid reply. Please try again.'
      );
    } finally {
      sendingRef.current = false;
      setLoading(false);
    }
  };

  const handleKeyDown = (event) => {
    if (
      event.key === 'Enter' &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      handleSend();
    }
  };

  const openDraft = (draft) => {
    try {
      validateTransferDraft(draft, wallet.id, wallets);
      navigate('/transfer', { state: { assistantDraft: draft } });
      setOpen(false);
    } catch (error) {
      setError(error.message);
    }
  };

  return (
    <>
      <Button
        ref={openButtonRef}
        type="primary"
        shape="circle"
        size="large"
        className="chat-fab"
        onClick={() => setOpen(true)}
        aria-label="Open chat"
        aria-expanded={open}
        aria-controls={open ? 'wallet-chat' : undefined}
      >
        <MessageOutlined />
      </Button>

      {open && (
        <div id="wallet-chat" className="chat-panel" role="region" aria-label="Meteor Wallet assistant">
          <div className="chat-header">
            <div className="chat-header-left">
              <div className="avatar-assistant">
                <RobotOutlined />
              </div>
              <div className="chat-header-text">
                <span className="chat-header-title">Meteor Wallet Assistant</span>
                <span className="chat-header-subtitle">
                  Nemotron + private wallet tools - drafts need your approval
                </span>
              </div>
            </div>
            <Button type="text" size="small" onClick={clearChat} disabled={loading}>
              New chat
            </Button>
            <Button
              type="text"
              size="small"
              shape="circle"
              icon={<CloseOutlined />}
              onClick={() => {
                setOpen(false);
                openButtonRef.current?.focus();
              }}
              aria-label="Close chat"
              className="close-btn"
            />
          </div>
          <Alert
            type="warning"
            showIcon
            message={`Admin demo - ${user?.name || 'no user selected'} - wallet ${wallet?.id ?? 'none'}. Not authenticated.`}
            description="Text you submit goes to external AI; wallet results stay local. Drafts are never auto-submitted. Do not include secrets or details you do not want sent."
          />
          {walletChat.error && (
            <Alert type="error" showIcon message={walletChat.error} />
          )}
          <List
            className="chat-messages"
            aria-label="Conversation"
            aria-live="polite"
            aria-busy={loading}
            dataSource={messages}
            renderItem={(msg, index) => (
              <List.Item className={`chat-message-wrapper ${msg.role}`} key={index}>
                <div className="chat-message-row">
                  <div className={`avatar ${msg.role}`}>
                    {msg.role === 'assistant' ? <RobotOutlined /> : <UserOutlined />}
                  </div>
                  <div className={`chat-bubble ${msg.role}`}>
                    {msg.walletData && (
                      <div><Text type="secondary">Tool results displayed locally; not sent to the model</Text></div>
                    )}
                    <Text className="message-text">{msg.content}</Text>
                    {msg.assistantResults?.map((result, index) => <AssistantResult key={index} result={result} onDraft={openDraft} />)}
                  </div>
                </div>
              </List.Item>
            )}
          >
            <div ref={messagesEndRef} />
          </List>
          {loading && (
            <div className="typing-indicator" role="status" aria-label="Assistant is replying">
              <span></span><span></span><span></span>
            </div>
          )}
          {error && <Alert type="error" showIcon message={error} />}
          {!messages.length && (
            <div style={{ padding: '0 12px' }}>
              <Text type="secondary">Try: “Show transfers from last week”, “My monthly activity”, “Prepare 100,000 VND to Alex”, or “Why is a transfer pending?”</Text>
            </div>
          )}
          <div className="chat-input-area">
            <Input.TextArea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              aria-label="Message Meteor Wallet assistant"
              placeholder="Search transfers, ask for a monthly report, or prepare a draft..."
              rows={1}
              maxLength={4000}
              autoSize={{ minRows: 1, maxRows: 4 }}
              disabled={loading || !walletChat.token}
              className="chat-input"
              autoFocus
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              aria-label="Send message"
              onClick={handleSend}
              loading={loading}
              disabled={!input.trim() || loading || !walletChat.token}
              className="send-btn"
            />
          </div>
          <Button
            type="text"
            size="small"
            onClick={() => selectUser(user.id)}
            disabled={loading || walletChat.loading || !wallet}
            loading={walletChat.loading}
          >
            Renew selection (expires after 15 minutes)
          </Button>
        </div>
      )}
    </>
  );
}

export default ChatBox;