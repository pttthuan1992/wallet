import { BankOutlined, FileTextOutlined, NumberOutlined, SendOutlined, UserOutlined } from '@ant-design/icons';
import { Button, Form, Input, InputNumber, message } from 'antd';
import { useEffect, useState } from 'react';

import { createTransfer } from '../api/client';
import { GetErrorMessage } from '../utils/messageUtils';

function TransferForm({ fromWalletId, selectedRecipient, walletIdByUser = {}, onTransferComplete }) {
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    if (selectedRecipient) {
      form.setFieldsValue({
        accountNumber: selectedRecipient.accountNumber,
        recipientName: selectedRecipient.name
      });
    }
  }, [form, selectedRecipient]);

  const handleFinish = async (values) => {
    if (!fromWalletId) {
      message.error('Select a user first.');
      return;
    }
    const toWalletId = selectedRecipient?.walletId ?? walletIdByUser[String(values.accountNumber)];
    if (!toWalletId) {
      message.error('Unknown recipient user ID.');
      return;
    }
    setLoading(true);
    try {
      await createTransfer({
        from_wallet_id: fromWalletId,
        to_wallet_id: toWalletId,
        amount: values.amount,
      });
      message.success('Transfer request submitted successfully');
      onTransferComplete({
        recipient: values.recipientName,
        accountNumber: values.accountNumber,
        amount: values.amount,
        note: values.note
      });
      form.resetFields(['amount', 'note']);
    } catch (error) {
      message.error(GetErrorMessage(error, 'Unable to submit transfer.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Form form={form} className="transfer-form" layout="vertical" onFinish={handleFinish}>
      <Form.Item name="accountNumber" label="Recipient User ID" rules={[{ required: true, message: 'Enter a user ID' }]}>
        <Input prefix={<NumberOutlined />} placeholder="Enter 12-digit user ID" />
      </Form.Item>
      <Form.Item name="recipientName" label="Recipient Name" rules={[{ required: true, message: 'Enter the recipient name' }]}>
        <Input prefix={<UserOutlined />} placeholder="e.g. Sarah Jenkins" />
      </Form.Item>
      <Form.Item name="amount" label="Amount to Transfer" rules={[{ required: true, message: 'Enter an amount' }]}>
        <InputNumber className="amount-input" min={1000} step={1000} precision={0} placeholder="0" addonAfter="VND" />
      </Form.Item>
      <Form.Item name="note" label="Note">
        <Input prefix={<FileTextOutlined />} placeholder="e.g. Freelance invoice payment" />
      </Form.Item>
      <Form.Item>
        <Button className="send-button" type="primary" htmlType="submit" loading={loading} icon={<SendOutlined />}>
          Send Money
        </Button>
      </Form.Item>
    </Form>
  );
}

export default TransferForm;
