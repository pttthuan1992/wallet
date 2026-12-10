import { Alert, Button, Modal, Space, Typography, message } from 'antd';
import { useEffect, useRef, useState } from 'react';
import { suggestTransferCategory } from '../api/client';
import { useCurrentUser } from '../UserContext';
import { validateAssistantResult } from '../utils/assistant';
import { GetErrorMessage } from '../utils/messageUtils';

export default function CategorySuggestion({ description, onApply }) {
  const { wallet, walletChat } = useCurrentUser();
  const [loading, setLoading] = useState(false);
  const [suggestion, setSuggestion] = useState(null);
  const generation = useRef(0);

  useEffect(() => {
    generation.current++;
    setSuggestion(null);
    setLoading(false);
  }, [description, walletChat.token]);

  const ask = () => {
    const text = description.trim();
    if (!text || loading || !walletChat.token) return;
    const current = ++generation.current;
    setLoading(true);
    Modal.confirm({
      title: 'Send this description to external AI?',
      content: <Space direction="vertical">
        <Typography.Text>Only the following text is sent. No wallet history, balances or selection token is sent to the model. Remove private details before continuing.</Typography.Text>
        <Typography.Text code>{text}</Typography.Text>
      </Space>,
      okText: 'Send description',
      onCancel: () => { if (current === generation.current) setLoading(false); },
      onOk: async () => {
        try {
          const result = await suggestTransferCategory(text, walletChat.token);
          validateAssistantResult(result, wallet.id);
          if (current === generation.current) setSuggestion(result);
        } catch (error) {
          if (current === generation.current) message.error(GetErrorMessage(error, 'Could not suggest a category.'));
        } finally {
          if (current === generation.current) setLoading(false);
        }
      }
    });
  };

  return (
    <Space direction="vertical" style={{ width: '100%', marginBottom: 16 }}>
      <Button onClick={ask} loading={loading} disabled={!description.trim() || !walletChat.token}>Suggest category with AI</Button>
      <Typography.Text type="secondary">Optional: sends only the note you approve. A suggestion is not saved until you apply it and submit the transfer.</Typography.Text>
      {suggestion && <Alert type="info" showIcon message={`${suggestion.category} · ${suggestion.confidence} model-reported confidence`}
        description={<Space direction="vertical">
          <Typography.Text>{suggestion.explanation}</Typography.Text>
          <Typography.Text>Confidence is not a calibrated probability. You can correct the category.</Typography.Text>
          <Button onClick={() => { onApply(suggestion.category); setSuggestion(null); }}>Apply suggestion</Button>
        </Space>} />}
    </Space>
  );
}
