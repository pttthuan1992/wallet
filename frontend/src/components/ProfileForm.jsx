import { useEffect, useState } from 'react';
import { Button, Form, Input, message, Spin } from 'antd';
import { getUserProfile, updateUserProfile } from '../api/client';
import { GetErrorMessage } from '../utils/messageUtils';
import { useCurrentUser } from '../UserContext';

function ProfileForm() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const { user } = useCurrentUser();
  const userId = user?.id;

  useEffect(() => {
    if (!userId) return;
    async function loadProfile() {
      try {
        const profile = await getUserProfile(userId);
        form.setFieldsValue(profile);
      } catch (error) {
        message.error(GetErrorMessage(error, 'Unable to load user profile.'));
      } finally {
        setLoading(false);
      }
    }
    loadProfile();
  }, [userId, form]);

  const handleFinish = async (values) => {
    setSaving(true);
    try {
      await updateUserProfile(userId, values);
      message.success('Profile updated successfully.');
    } catch (error) {
      message.error(GetErrorMessage(error, 'Failed to save profile.'));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <Spin tip="Loading profile..." />;
  }

  return (
    <Form form={form} layout="vertical" onFinish={handleFinish}>
      <Form.Item name="name" label="Name" rules={[{ required: true, message: 'Please enter your name' }]}> 
        <Input placeholder="Full name" />
      </Form.Item>
      <Form.Item>
        <Button type="primary" htmlType="submit" loading={saving}>
          Save Profile
        </Button>
      </Form.Item>
    </Form>
  );
}

export default ProfileForm;
