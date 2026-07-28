import { Card, Typography } from 'antd';
import ProfileForm from '../components/ProfileForm';

function UserProfile() {
  return (
    <Card title="User Profile" style={{ maxWidth: 720, margin: '0 auto' }}>
      <Typography.Paragraph>
        Manage your profile information, email, and contact details here.
      </Typography.Paragraph>
      <ProfileForm />
    </Card>
  );
}

export default UserProfile;
