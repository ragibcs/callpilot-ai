import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import type { ReactNode } from 'react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';

import NewCampaignWizardPage from '../(workspace)/campaigns/new/page';
import EditCampaignPage from './[campaignId]/edit/page';

const mocks = vi.hoisted(() => ({
    callpilotFetch: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    defaults: vi.fn(),
    configList: vi.fn(),
    campaign: vi.fn(),
    router: { push: vi.fn(), replace: vi.fn() },
    auth: { user: { id: 'operator' }, loading: false, getAccessToken: vi.fn(async () => 'test-token'), redirectToLogin: vi.fn() },
}));

vi.mock('next/navigation', () => ({
    useRouter: () => mocks.router,
    useParams: () => ({ campaignId: '42' }),
}));
vi.mock('@/lib/auth', () => ({ useAuth: () => mocks.auth }));
vi.mock('@/lib/callpilotApi', () => ({ callpilotFetch: mocks.callpilotFetch }));
vi.mock('@/components/ui/select', () => {
    const Wrapper = ({ children }: { children: ReactNode }) => <div>{children}</div>;
    return { Select: Wrapper, SelectContent: Wrapper, SelectItem: Wrapper, SelectTrigger: Wrapper, SelectValue: () => null };
});
vi.mock('@/client/sdk.gen', () => ({
    createCampaignApiV1CampaignCreatePost: mocks.create,
    updateCampaignApiV1CampaignCampaignIdPatch: mocks.update,
    getCampaignApiV1CampaignCampaignIdGet: mocks.campaign,
    getCampaignDefaultsApiV1OrganizationsCampaignDefaultsGet: mocks.defaults,
    listTelephonyConfigurationsApiV1OrganizationsTelephonyConfigsGet: mocks.configList,
}));
vi.mock('./CsvUploadSelector', () => ({
    default: ({ onFileUploaded }: { onFileUploaded: (key: string, name: string) => void }) => (
        <button type="button" onClick={() => onFileUploaded('test-file', 'contacts.csv')}>Select test CSV</button>
    ),
}));
vi.mock('./TrafficSplitEditor', () => ({
    default: ({ onChange }: { onChange: (variants: { workflow_id: number; workflow_definition_id: null; weight: number }[]) => void }) => (
        <button type="button" onClick={() => onChange([{ workflow_id: 1, workflow_definition_id: null, weight: 100 }])}>Select test workflow</button>
    ),
    trafficSplitError: (variants: { workflow_id: number }[]) => variants.some((variant) => variant.workflow_id === 0),
}));

const retryConfig = {
    enabled: true, max_retries: 0, retry_delay_seconds: 120,
    retry_on_busy: true, retry_on_no_answer: true, retry_on_voicemail: true,
};

beforeEach(() => {
    vi.stubGlobal('ResizeObserver', class {
        observe() {}
        unobserve() {}
        disconnect() {}
    });

    mocks.callpilotFetch.mockReset().mockResolvedValue({ id: 42 });
    mocks.create.mockReset().mockResolvedValue({ data: { id: 42 } });
    mocks.update.mockReset().mockResolvedValue({ data: { id: 42 } });
    mocks.defaults.mockResolvedValue({
        data: { concurrent_call_limit: 2, from_numbers_count: 1, default_retry_config: retryConfig },
    });
    mocks.configList.mockResolvedValue({
        data: { configurations: [{ id: 7, name: 'Default', provider: 'test', is_default_outbound: true, phone_number_count: 1 }] },
    });
    mocks.campaign.mockResolvedValue({
        data: { name: 'Call campaign', workflow_id: 1, state: 'draft', rate_limit_per_second: 1, telephony_configuration_id: 7, retry_config: retryConfig },
    });
});

afterEach(() => vi.unstubAllGlobals());

it('submits zero max_retries when configured in the new campaign wizard', async () => {
    const { container } = render(<NewCampaignWizardPage />);
    fireEvent.click(screen.getByRole('button', { name: 'Continue to retry rules' }));
    const retriesInput = container.querySelector('input[type="number"]') as HTMLInputElement;
    expect(retriesInput).not.toBeNull();
    fireEvent.change(retriesInput, { target: { value: '0' } });

    fireEvent.click(screen.getByRole('button', { name: 'Continue to launch' }));
    fireEvent.click(screen.getByRole('button', { name: 'Launch campaign' }));

    await waitFor(() => expect(mocks.callpilotFetch).toHaveBeenCalledTimes(1));
    const [url, init] = mocks.callpilotFetch.mock.calls[0];
    expect(url).toBe('/api/v1/campaign/create');
    expect(JSON.parse(init.body).retry_config).toMatchObject({ enabled: false, max_retries: 0 });
});

it.each([['0', 0], ['3', 3], ['', 2]])('saves edited retry limit %j as %d', async (input, expected) => {
    render(<EditCampaignPage />);
    const field = await screen.findByLabelText<HTMLInputElement>('Max Retries');
    expect(field.value).toBe('0');
    fireEvent.change(field, { target: { value: input } });

    fireEvent.click(screen.getByRole('button', { name: 'Save Changes' }));
    await waitFor(() => expect(mocks.update).toHaveBeenCalledTimes(1));
    expect(mocks.update.mock.calls[0][0].body.retry_config.max_retries).toBe(expected);
});
