import React, { useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import mermaid from 'mermaid';

// 初始化 Mermaid
mermaid.initialize({
    startOnLoad: false,
    theme: 'default',
    securityLevel: 'loose',
});

interface MarkdownRendererProps {
    content: string;
    className?: string;
}

// Mermaid 图表组件
const MermaidChart: React.FC<{ chart: string }> = ({ chart }) => {
    const ref = useRef<HTMLDivElement>(null);
    const [svg, setSvg] = React.useState<string>('');
    const [error, setError] = React.useState<string>('');

    useEffect(() => {
        const renderChart = async () => {
            if (!chart.trim()) return;

            try {
                const id = `mermaid-${Math.random().toString(36).substr(2, 9)}`;
                const { svg } = await mermaid.render(id, chart);
                setSvg(svg);
                setError('');
            } catch (err) {
                console.error('Mermaid render error:', err);
                setError(`图表渲染失败: ${err}`);
            }
        };
        renderChart();
    }, [chart]);

    if (error) {
        return (
            <div style={{
                background: '#fff2f0',
                border: '1px solid #ffccc7',
                padding: 12,
                borderRadius: 4,
                fontSize: 12
            }}>
                <div style={{ color: '#ff4d4f', marginBottom: 4 }}>⚠️ {error}</div>
                <pre style={{ margin: 0, fontSize: 11, color: '#666' }}>{chart}</pre>
            </div>
        );
    }

    return (
        <div
            ref={ref}
            style={{
                display: 'flex',
                justifyContent: 'center',
                margin: '16px 0',
                overflow: 'auto'
            }}
            dangerouslySetInnerHTML={{ __html: svg }}
        />
    );
};

const MarkdownRenderer: React.FC<MarkdownRendererProps> = ({ content, className }) => {
    return (
        <div className={`markdown-body ${className || ''}`}>
            <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                rehypePlugins={[rehypeRaw]}
                components={{
                    // 代码块渲染
                    code({ node, className, children, ...props }) {
                        const match = /language-(\w+)/.exec(className || '');
                        const language = match ? match[1] : '';
                        const codeString = String(children).replace(/\n$/, '');

                        // Mermaid 图表
                        if (language === 'mermaid') {
                            return <MermaidChart chart={codeString} />;
                        }

                        // 普通代码块
                        if (match) {
                            return (
                                <div style={{ position: 'relative' }}>
                                    <div style={{
                                        position: 'absolute',
                                        top: 0,
                                        right: 0,
                                        padding: '2px 8px',
                                        background: '#e8e8e8',
                                        borderRadius: '0 4px 0 4px',
                                        fontSize: 10,
                                        color: '#666'
                                    }}>
                                        {language}
                                    </div>
                                    <pre style={{
                                        background: '#f6f8fa',
                                        padding: 16,
                                        paddingTop: 24,
                                        borderRadius: 6,
                                        overflow: 'auto',
                                        fontSize: 13,
                                        lineHeight: 1.5
                                    }}>
                                        <code className={className} {...props}>
                                            {children}
                                        </code>
                                    </pre>
                                </div>
                            );
                        }

                        // 行内代码
                        return (
                            <code
                                style={{
                                    background: '#f0f0f0',
                                    padding: '2px 6px',
                                    borderRadius: 4,
                                    fontSize: '0.9em'
                                }}
                                {...props}
                            >
                                {children}
                            </code>
                        );
                    },
                    // 表格样式
                    table({ children }) {
                        return (
                            <div style={{ overflowX: 'auto', marginBottom: 16 }}>
                                <table style={{
                                    width: '100%',
                                    borderCollapse: 'collapse',
                                    fontSize: 14
                                }}>
                                    {children}
                                </table>
                            </div>
                        );
                    },
                    th({ children }) {
                        return (
                            <th style={{
                                background: '#fafafa',
                                border: '1px solid #e8e8e8',
                                padding: '8px 12px',
                                textAlign: 'left',
                                fontWeight: 600
                            }}>
                                {children}
                            </th>
                        );
                    },
                    td({ children }) {
                        return (
                            <td style={{
                                border: '1px solid #e8e8e8',
                                padding: '8px 12px'
                            }}>
                                {children}
                            </td>
                        );
                    },
                    // 引用块
                    blockquote({ children }) {
                        return (
                            <blockquote style={{
                                borderLeft: '4px solid #1890ff',
                                margin: '16px 0',
                                paddingLeft: 16,
                                color: '#666'
                            }}>
                                {children}
                            </blockquote>
                        );
                    },
                    // 链接
                    a({ href, children }) {
                        return (
                            <a
                                href={href}
                                target="_blank"
                                rel="noopener noreferrer"
                                style={{ color: '#1890ff' }}
                            >
                                {children}
                            </a>
                        );
                    }
                }}
            >
                {content}
            </ReactMarkdown>
        </div>
    );
};

export default MarkdownRenderer;
