import { BankOutlined, FileTextOutlined, NumberOutlined, SendOutlined, UserOutlined } from '@ant-design/icons';
import { Alert, Button, Checkbox, Form, Input, InputNumber, Select, message } from 'antd';
import { useEffect, useState } from 'react';

import { createTransfer } from '../api/client';
import { GetErrorMessage } from '../utils/messageUtils';
import { moneyInputProps } from '../utils/moneyInput';
import { categoryOptions } from '../utils/assistant';
import CategorySuggestion from './CategorySuggestion';

function TransferForm({ fromWalletId, selectedRecipient, walletIdByUser = {}, recipientNameByUser = {}, onTransferComplete, draft = null }) {
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();
  const note = Form.useWatch('note', form) || '';
  const accountNumber = Form.useWatch('accountNumber', form);

  useEffect(() => {
    form.setFieldValue('recipientName', recipientNameByUser[String(accountNumber)] || '');
  }, [accountNumber, recipientNameByUser, form]);

  useEffect(() => {
    if (selectedRecipient) {
      form.setFieldsValue({
        accountNumber: selectedRecipient.accountNumber,
        recipientName: selectedRecipient.name
      });
    }
  }, [form, selectedRecipient]);

  useEffect(() => {
    if (draft) {
      form.setFieldsValue({
        accountNumber: draft.recipient_user_id,
        recipientName: draft.recipient_name,
        amount: Number(draft.amount), note: draft.note, reviewed: false
      });
    }
  }, [draft, form]);

  const handleFinish = async (values) => {
    if (!fromWalletId) {
      message.error('Select a user first.');
      return;
    }
    const toWalletId = walletIdByUser[String(values.accountNumber)];
    if (!toWalletId) {
      message.error('Unknown recipient user ID.');
      return;
    }
    if (toWalletId === fromWalletId) {
      message.error('Choose a different destination wallet.');
      return;
    }
    setLoading(true);
    try {
      const result = await createTransfer({
        from_wallet_id: fromWalletId,
        to_wallet_id: toWalletId,
        amount: values.amount,
        note: values.note || '',
        category: values.category || 'Uncategorized',
      });
      if (result.status === 'pending_review') {
        message.warning('Transfer is pending review. Funds have not moved.');
      } else if (result.status === 'completed') {
        message.success('Transfer completed successfully');
      } else {
        message.warning(`Transfer status: ${result.status}`);
      }
      onTransferComplete({
        recipient: values.recipientName,
        accountNumber: values.accountNumber,
        amount: values.amount,
        note: values.note
      });
      form.resetFields(['amount', 'note', 'category', 'reviewed']);
    } catch (error) {
      message.error(GetErrorMessage(error, 'Unable to submit transfer.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Form form={form} className="transfer-form" layout="vertical" onFinish={handleFinish} initialValues={{ category: 'Uncategorized' }}
      onValuesChange={(changed) => {
        if (draft && ['accountNumber', 'amount', 'note'].some((key) => key in changed)) form.setFieldValue('reviewed', false);
      }}>
      {draft && <Alert type="info" showIcon message="AI-prepared draft: nothing has been sent."
        description="Check the recipient ID, amount and note. You must review and explicitly submit this form." style={{ marginBottom: 16 }} />}
      <Form.Item name="accountNumber" label="Recipient User ID" rules={[{ required: true, message: 'Enter a user ID' }]}>
        <Input prefix={<NumberOutlined />} placeholder="Enter 12-digit user ID" />
      </Form.Item>
      <Form.Item name="recipientName" label="Recipient Name" rules={[{ required: true, message: 'Enter the recipient name' }]}>
        <Input prefix={<UserOutlined />} placeholder="Resolved from recipient user ID" readOnly />
      </Form.Item>
      <Form.Item name="amount" label="Amount to Transfer" rules={[{ required: true, message: 'Enter an amount' }]}>
        <InputNumber {...moneyInputProps} className="amount-input" min={1000} step={1000} precision={0} placeholder="0" addonAfter="VND" />
      </Form.Item>
      <Form.Item name="note" label="Note">
        <Input prefix={<FileTextOutlined />} placeholder="e.g. Freelance invoice payment" maxLength={500} />
      </Form.Item>
      <Form.Item name="category" label="Transfer purpose">
        <Select options={categoryOptions} />
      </Form.Item>
      <CategorySuggestion description={note} onApply={(category) => form.setFieldsValue({ category })} />
      {draft && <Form.Item name="reviewed" valuePropName="checked" rules={[{
        validator: (_, value) => value ? Promise.resolve() : Promise.reject(new Error('Please review the draft before sending.'))
      }]}>
        <Checkbox>I have checked the recipient and amount and want to submit this transfer.</Checkbox>
      </Form.Item>}
      <Form.Item>
        <Button className="send-button" type="primary" htmlType="submit" loading={loading} icon={<SendOutlined />}>
          Send Money
        </Button>
      </Form.Item>
    </Form>
  );
}

export default TransferForm;
