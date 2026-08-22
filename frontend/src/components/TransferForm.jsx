import { BankOutlined, FileTextOutlined, NumberOutlined, SendOutlined, UserOutlined } from '@ant-design/icons';
import { Button, Form, Input, InputNumber, message } from 'antd';
import { useEffect, useState } from 'react';

import { createTransfer } from '../api/client';

function TransferForm({ selectedRecipient, onTransferComplete }) {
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
    setLoading(true);
    try {
      await createTransfer({
        from_wallet_id: 1,
        to_wallet_id: Number(values.accountNumber),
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
      message.error('Unable to submit transfer.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Form form={form} className="transfer-form" layout="vertical" onFinish={handleFinish}>
      <Form.Item name="accountNumber" label="Recipient Account Number" rules={[{ required: true, message: 'Enter an account number' }]}>
        <Input prefix={<NumberOutlined />} placeholder="Enter IBAN or account number" />
      </Form.Item>
      <Form.Item name="recipientName" label="Recipient Name" rules={[{ required: true, message: 'Enter the recipient name' }]}>
        <Input prefix={<UserOutlined />} placeholder="e.g. Sarah Jenkins" />
      </Form.Item>
      <Form.Item name="amount" label="Amount to Transfer" rules={[{ required: true, message: 'Enter an amount' }]}>
        <InputNumber className="amount-input" min={1} precision={2} prefix="$" placeholder="0.00" addonAfter="USD" />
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
